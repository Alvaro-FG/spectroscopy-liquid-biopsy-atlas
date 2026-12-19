/* Shared helpers: data loading, formatting, filters, tables, CSV export, footer. */
(function () {
  "use strict";
  const Site = (window.Site = {});
  const cache = {};

  Site.load = function (name) {
    if (!cache[name]) {
      cache[name] = fetch(`data/${name}.json`, { cache: "no-cache" }).then((r) => {
        if (!r.ok) throw new Error(`Could not load data/${name}.json (${r.status})`);
        return r.json();
      });
    }
    return cache[name];
  };

  /* el('a', {href: '#', class: 'x'}, 'text', child) — strings become text nodes, never HTML */
  Site.el = function (tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === "class") node.className = v;
      else if (k === "dataset") Object.assign(node.dataset, v);
      else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v === true ? "" : v);
    }
    for (const c of children.flat()) {
      if (c == null || c === false || c === "") continue;
      node.append(c instanceof Node ? c : document.createTextNode(String(c)));
    }
    return node;
  };
  const el = Site.el;

  Site.split = function (v) {
    const out = [];
    let depth = 0, cur = "";
    for (const ch of String(v || "")) {
      if (ch === "(") depth++;
      else if (ch === ")") depth = Math.max(0, depth - 1);
      if (ch === ";" && depth === 0) { out.push(cur); cur = ""; } else cur += ch;
    }
    out.push(cur);
    return out.map((s) => s.trim()).filter(Boolean);
  };

  const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  Site.fmt = {
    int: (n) => (n == null || n === "" ? "" : Number(n).toLocaleString("en-GB")),
    pct: (v) => (v == null || v === "" ? "" : `${Number(v).toFixed(Number(v) % 1 ? 1 : 0)}%`),
    auc: (v) => (v == null || v === "" ? "" : Number(v).toFixed(2)),
    date: (iso) => {
      if (!iso || iso === "NR") return iso || "";
      const [y, m, d] = String(iso).split("-");
      if (!m) return y;
      if (!d) return `${MONTHS[+m - 1]} ${y}`;
      return `${+d} ${MONTHS[+m - 1]} ${y}`;
    },
    bytes: (b) => (b > 1e6 ? `${(b / 1e6).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1e3))} KB`),
  };

  Site.doiLink = (doi) => (doi ? el("a", { href: `https://doi.org/${doi}`, rel: "noopener" }, doi) : "");
  Site.link = (href, text) => (href && /^https?:\/\//.test(href) ? el("a", { href, rel: "noopener" }, text || href) : text || href || "");

  /* footer and meta */
  Site.meta = Site.load("meta");
  Site.meta.then((m) => {
    const foot = document.querySelector("[data-footer]");
    if (foot && !foot.childElementCount) foot.replaceChildren(
      el("p", null, `${m.title}. Version ${m.version}, last updated ${Site.fmt.date(m.last_updated)}.`),
      el("p", null, "Data licensed ", el("a", { href: m.license_data_url || "https://creativecommons.org/licenses/by/4.0/" }, m.license_data || "CC BY 4.0"),
        `; website code ${m.license_code || "MIT"}.`,
        m.repository_url ? [" Source, update protocol and issue tracker on ", el("a", { href: m.repository_url }, "GitHub"), "."] : ""),
      el("p", null, "Performance figures are as reported by each study's authors and are not comparable across studies. Check the original papers before relying on them, and cite them when you use them. Linked papers and datasets belong to their authors; see ", el("a", { href: "methods.html#licence" }, "Licence and credit"), ".")
    );
    document.querySelectorAll("[data-repo-link]").forEach((a) => {
      if (m.repository_url) a.href = m.repository_url + (a.dataset.repoLink || "");
      else a.replaceWith(document.createTextNode(a.textContent));
    });
  }).catch(() => {});

  /* CSV export */
  Site.toCSV = function (rows, columns) {
    const esc = (v) => {
      if (v == null) return "";
      if (Array.isArray(v)) v = v.map((x) => (typeof x === "object" ? x.id : x)).join("; ");
      const s = String(v);
      return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
    };
    return [columns.join(","), ...rows.map((r) => columns.map((c) => esc(r[c])).join(","))].join("\r\n");
  };
  Site.download = function (filename, text) {
    const blob = new Blob(["﻿" + text], { type: "text/csv;charset=utf-8" });
    const a = el("a", { href: URL.createObjectURL(blob), download: filename });
    document.body.append(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
  };
  Site.columns = (table) => Site.load("dictionary").then((d) => d[table].columns.map((c) => c.name));

  /* URL state: ?key=value for filters, so filtered views can be shared */
  Site.params = {
    get: (k) => new URLSearchParams(location.search).get(k),
    set: (obj) => {
      const p = new URLSearchParams(location.search);
      for (const [k, v] of Object.entries(obj)) {
        if (v == null || v === "" || v === false) p.delete(k); else p.set(k, v === true ? "1" : v);
      }
      const q = p.toString();
      try {
        history.replaceState(null, "", q ? `?${q}${location.hash}` : location.pathname + location.hash);
      } catch (e) { /* some embedded or sandboxed viewers do not allow address changes; filtering still works */ }
    },
  };

  /* Filters ------------------------------------------------------------------------------------ */
  /* defs: {key, label, type: 'search'|'select'|'check'|'range', options, test(row, value), fields} */
  Site.Filters = class {
    constructor(form, defs, onChange) {
      this.form = form;
      this.defs = defs;
      this.onChange = onChange;
      this.controls = {};
      for (const d of defs) form.append(this.build(d));
      const reset = el("button", { type: "button", class: "btn btn-quiet", onclick: () => this.reset() }, "Clear filters");
      form.append(reset);
      form.addEventListener("submit", (e) => e.preventDefault());
    }
    build(d) {
      const fromUrl = Site.params.get(d.key);
      if (d.type === "search") {
        const input = el("input", { type: "search", placeholder: d.placeholder || "Search", "aria-label": d.label, value: fromUrl || "" });
        let t;
        input.addEventListener("input", () => { clearTimeout(t); t = setTimeout(() => this.changed(), 150); });
        this.controls[d.key] = input;
        return el("label", null, d.label, input);
      }
      if (d.type === "check") {
        const input = el("input", { type: "checkbox", checked: fromUrl === "1" });
        input.addEventListener("change", () => this.changed());
        this.controls[d.key] = input;
        return el("label", { class: "check" }, input, d.label);
      }
      if (d.type === "range") {
        const mk = (key, label, val) => {
          const s = el("select", { "aria-label": label },
            ...d.options.map((o) => el("option", { value: o, selected: String(o) === String(val) }, o)));
          s.addEventListener("change", () => this.changed());
          this.controls[key] = s;
          return s;
        };
        const lo = mk(`${d.key}_from`, `${d.label} from`, Site.params.get(`${d.key}_from`) || d.options[0]);
        const hi = mk(`${d.key}_to`, `${d.label} to`, Site.params.get(`${d.key}_to`) || d.options[d.options.length - 1]);
        return el("label", null, d.label, el("span", { style: "display:flex;gap:0.35rem;align-items:center" }, lo, "to", hi));
      }
      const sel = el("select", { "aria-label": d.label },
        el("option", { value: "" }, d.all || "All"),
        ...d.options.map((o) => {
          const [value, text] = Array.isArray(o) ? o : [o, o];
          return el("option", { value, selected: value === fromUrl }, text);
        }));
      sel.addEventListener("change", () => this.changed());
      this.controls[d.key] = sel;
      return el("label", null, d.label, sel);
    }
    values() {
      const v = {};
      for (const d of this.defs) {
        if (d.type === "range") {
          v[`${d.key}_from`] = this.controls[`${d.key}_from`].value;
          v[`${d.key}_to`] = this.controls[`${d.key}_to`].value;
        } else if (d.type === "check") v[d.key] = this.controls[d.key].checked;
        else v[d.key] = this.controls[d.key].value.trim();
      }
      return v;
    }
    apply(rows) {
      const v = this.values();
      return rows.filter((r) => this.defs.every((d) => {
        if (d.type === "range") return d.test(r, v[`${d.key}_from`], v[`${d.key}_to`]);
        const val = v[d.key];
        if (val === "" || val === false) return true;
        if (d.type === "search") {
          const words = val.toLowerCase().split(/\s+/).filter(Boolean);
          const hay = d.fields.map((f) => (Array.isArray(r[f]) ? r[f].map((x) => x.id || x).join(" ") : r[f] || "")).join(" ").toLowerCase();
          return words.every((w) => hay.includes(w));
        }
        return d.test(r, val);
      }));
    }
    changed() {
      const v = this.values();
      const state = {};
      for (const d of this.defs) {
        if (d.type === "range") {
          state[`${d.key}_from`] = v[`${d.key}_from`] === String(d.options[0]) ? "" : v[`${d.key}_from`];
          state[`${d.key}_to`] = v[`${d.key}_to`] === String(d.options[d.options.length - 1]) ? "" : v[`${d.key}_to`];
        } else state[d.key] = v[d.key];
      }
      Site.params.set(state);
      this.onChange();
    }
    reset() {
      for (const d of this.defs) {
        if (d.type === "range") {
          this.controls[`${d.key}_from`].value = d.options[0];
          this.controls[`${d.key}_to`].value = d.options[d.options.length - 1];
        } else if (d.type === "check") this.controls[d.key].checked = false;
        else this.controls[d.key].value = "";
      }
      Site.params.set({ id: "" });
      this.changed();
    }
  };

  /* Table ---------------------------------------------------------------------------------------- */
  /* columns: {key, label, num, sortValue(row), render(row) -> Node|string, className} */
  Site.Table = class {
    constructor({ container, columns, detail, pageSize = 50, idKey = "id", label = "records", defaultSort }) {
      this.container = container;
      this.columns = columns;
      this.detail = detail;
      this.pageSize = pageSize;
      this.idKey = idKey;
      this.label = label;
      this.shown = pageSize;
      this.sort = defaultSort || null;
      this.open = new Set();
      this.rows = [];
      this.table = el("table", { class: "data" });
      this.thead = el("thead");
      this.tbody = el("tbody");
      this.table.append(this.thead, this.tbody);
      this.more = el("div", { class: "more" });
      container.replaceChildren(el("div", { class: "table-wrap" }, this.table), this.more);
      this.renderHead();
    }
    renderHead() {
      const tr = el("tr", null, el("th", { scope: "col" }, el("span", { class: "visually-hidden" }, "Details")));
      for (const c of this.columns) {
        const th = el("th", { scope: "col", class: c.num ? "num" : null });
        if (c.sortable === false) th.append(c.label);
        else {
          if (this.sort && this.sort.key === c.key) th.setAttribute("aria-sort", this.sort.dir > 0 ? "ascending" : "descending");
          th.append(el("button", { type: "button", onclick: () => this.sortBy(c.key) }, c.label));
        }
        tr.append(th);
      }
      this.thead.replaceChildren(tr);
    }
    sortBy(key) {
      const col = this.columns.find((c) => c.key === key);
      if (this.sort && this.sort.key === key) this.sort.dir = -this.sort.dir;
      else this.sort = { key, dir: col && col.num ? -1 : 1 };
      this.renderHead();
      this.render();
    }
    setRows(rows) {
      this.rows = rows;
      this.shown = this.pageSize;
      this.render();
    }
    sorted() {
      if (!this.sort) return this.rows;
      const col = this.columns.find((c) => c.key === this.sort.key);
      const val = col.sortValue || ((r) => r[col.key]);
      const dir = this.sort.dir;
      return this.rows.slice().sort((a, b) => {
        const x = val(a), y = val(b);
        const ex = x == null || x === "", ey = y == null || y === "";
        if (ex && ey) return 0;
        if (ex) return 1;
        if (ey) return -1;
        if (typeof x === "number" && typeof y === "number") return (x - y) * dir;
        return String(x).localeCompare(String(y), "en", { numeric: true }) * dir;
      });
    }
    render() {
      const rows = this.sorted();
      const frag = document.createDocumentFragment();
      for (const r of rows.slice(0, this.shown)) {
        const id = r[this.idKey];
        const isOpen = this.open.has(id);
        const btn = el("button", { type: "button", class: "toggle", "aria-expanded": String(isOpen), "aria-label": `Show details for ${id}` });
        const tr = el("tr", { class: "row", "aria-expanded": String(isOpen), dataset: { id } }, el("td", null, btn));
        for (const c of this.columns) {
          const v = c.render ? c.render(r) : r[c.key];
          tr.append(el("td", { class: [c.num ? "num" : "", c.className || ""].join(" ").trim() || null }, v == null ? "" : v));
        }
        tr.addEventListener("click", (e) => {
          if (e.target.closest("a")) return;
          this.toggle(id);
        });
        frag.append(tr);
        if (isOpen) frag.append(this.detailRow(r));
      }
      this.tbody.replaceChildren(frag);
      const left = rows.length - this.shown;
      this.more.replaceChildren(left > 0
        ? el("button", { type: "button", class: "btn", onclick: () => { this.shown += this.pageSize; this.render(); } },
          `Show ${Math.min(left, this.pageSize)} more of ${left} remaining`)
        : "");
      if (!rows.length) {
        this.tbody.replaceChildren(el("tr", null, el("td", { colspan: this.columns.length + 1, class: "muted" }, `No ${this.label} match these filters.`)));
      }
    }
    detailRow(r) {
      return el("tr", { class: "detail-row" }, el("td", { colspan: this.columns.length + 1, class: "detail-cell" }, this.detail(r)));
    }
    toggle(id, force) {
      const willOpen = force != null ? force : !this.open.has(id);
      if (willOpen) this.open.add(id); else this.open.delete(id);
      this.render();
    }
    reveal(id) {
      const rows = this.sorted();
      const i = rows.findIndex((r) => r[this.idKey] === id);
      if (i < 0) return false;
      if (i >= this.shown) this.shown = i + 1;
      this.open.add(id);
      this.render();
      const tr = this.tbody.querySelector(`tr[data-id="${CSS.escape(id)}"]`);
      if (tr) {
        tr.scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
        tr.querySelector(".toggle").focus({ preventScroll: true });
      }
      return true;
    }
  };

  /* definition list for detail panels: [label, value, {full:true}] */
  Site.details = function (items) {
    const dl = el("dl", { class: "detail" });
    for (const [label, value, opts] of items) {
      if (value == null || value === "" || (Array.isArray(value) && !value.length)) continue;
      dl.append(el("div", { class: [opts && opts.full ? "full" : "", opts && opts.cls ? opts.cls : ""].join(" ").trim() || null },
        el("dt", null, label), el("dd", null, value)));
    }
    return dl;
  };

  Site.fail = function (container, err) {
    container.replaceChildren(el("p", { class: "muted" },
      "The data could not be loaded. If you opened this file directly from your computer, run a local web server instead (see the README). ",
      String(err && err.message ? err.message : err)));
  };
})();

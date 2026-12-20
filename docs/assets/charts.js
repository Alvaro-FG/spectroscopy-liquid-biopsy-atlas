/* Charts drawn with d3 v7. Colours come from CSS variables, so light and dark mode both work. */
(function () {
  "use strict";
  const Charts = (window.Charts = {});
  const el = Site.el;
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const series = () => [1, 2, 3, 4, 5].map((i) => css(`--s${i}`));
  const FAMILIES = ["Raman", "IR", "Raman+IR"];
  const FAMILY_LABEL = { Raman: "Raman family", IR: "Infrared family", "Raman+IR": "Raman and infrared" };
  const SHAPES = { Raman: d3.symbolCircle, IR: d3.symbolTriangle, "Raman+IR": d3.symbolSquare };
  Charts.FAMILY_LABEL = FAMILY_LABEL;

  function frame(container, label) {
    container.replaceChildren();
    const width = Math.max(300, container.clientWidth);
    const svg = d3.select(container).append("svg").attr("role", "img").attr("aria-label", label);
    return { svg, width };
  }

  function tip(container) {
    const box = el("div", { class: "tip", "aria-hidden": "true" });
    box.hidden = true;
    container.append(box);
    return {
      show(px, py, value, lines, color) {
        box.replaceChildren(
          el("div", { class: "v" }, color ? el("span", { class: "key", style: `background:${color}` }) : "", value),
          ...lines.filter(Boolean).map((l) => el("div", { class: "k" }, l)));
        box.hidden = false;
        const w = box.offsetWidth, h = box.offsetHeight, cw = container.clientWidth;
        let x = px + 14, y = py - h - 10;
        if (x + w > cw) x = Math.max(0, px - w - 14);
        if (y < 0) y = py + 14;
        box.style.left = `${x}px`;
        box.style.top = `${y}px`;
      },
      hide() { box.hidden = true; },
    };
  }

  function measure(svg, texts, cls) {
    const t = svg.append("text").attr("class", cls || null).style("visibility", "hidden");
    let w = 0;
    for (const s of texts) { t.text(s); w = Math.max(w, t.node().getComputedTextLength()); }
    t.remove();
    return w;
  }

  /* legend items: {label, mark(g, color)}; wraps to the available width, returns its height */
  function legend(svg, items, width) {
    const g = svg.append("g").attr("class", "legend");
    let x = 0, y = 0;
    for (const it of items) {
      const gi = g.append("g");
      it.mark(gi.append("g").attr("transform", "translate(6,0)"));
      const t = gi.append("text").attr("x", 17).attr("dy", "0.35em").text(it.label);
      const w = 17 + t.node().getComputedTextLength() + 20;
      if (x > 0 && x + w > width) { x = 0; y += 20; }
      gi.attr("transform", `translate(${x},${y + 8})`);
      x += w;
    }
    return y + 26;
  }
  const rectMark = (color) => (g) => g.append("rect").attr("x", -5).attr("y", -5).attr("width", 10).attr("height", 10).attr("rx", 2).attr("fill", color);

  function topRounded(x, y, w, h, r) {
    r = Math.max(0, Math.min(r, w / 2, h));
    return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
  }

  function styleAxis(g) {
    g.attr("font-size", null).attr("font-family", null);
  }

  /* Stacked columns: counts per year by category ---------------------------------------------- */
  function stackedYears(container, opts) {
    const { label, years, keys, keyLabel, colors, count, valueWord } = opts;
    const { svg, width } = frame(container, label);
    const legendH = legend(svg, keys.map((k, i) => ({ label: keyLabel[k] || k, mark: rectMark(colors[i]) })), width);
    const table = years.map((year) => {
      const o = { year };
      for (const k of keys) o[k] = count(year, k);
      o.total = keys.reduce((s, k) => s + o[k], 0);
      return o;
    });
    const maxT = d3.max(table, (d) => d.total) || 1;
    const y = d3.scaleLinear([0, maxT], [0, 1]).nice();
    const yTicks = y.ticks(Math.min(5, y.domain()[1])).filter(Number.isInteger);
    const ml = measure(svg, yTicks.map(String)) + 12;
    const top = legendH + 8, plotH = opts.plotH || 210, H = top + plotH + 28;
    svg.attr("viewBox", `0 0 ${width} ${H}`).attr("width", width).attr("height", H);
    container.style.minHeight = `${H}px`;
    const x = d3.scaleBand(years, [ml, width - 4]).paddingInner(0.2);
    const yy = d3.scaleLinear(y.domain(), [top + plotH, top]);
    svg.append("g").attr("class", "grid").selectAll("line").data(yTicks).join("line")
      .attr("x1", ml).attr("x2", width - 4).attr("y1", (d) => yy(d)).attr("y2", (d) => yy(d));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${ml - 6},0)`)
      .call(d3.axisLeft(yy).tickValues(yTicks).tickFormat(d3.format("d")).tickSize(0)).call(styleAxis)
      .call((g) => g.select(".domain").remove());
    const step = opts.tickStep || (width < 520 ? 10 : 5);
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${top + plotH})`)
      .call(d3.axisBottom(x).tickValues(years.filter((yr) => (opts.tickStep ? (yr - years[0]) % step === 0 : yr % step === 0))).tickSizeOuter(0)).call(styleAxis);
    const bw = Math.min(24, x.bandwidth());
    const off = (x.bandwidth() - bw) / 2;
    const hover = svg.append("rect").attr("fill", css("--trace-wash")).attr("y", top).attr("height", plotH).attr("visibility", "hidden");
    const gBars = svg.append("g");
    for (const d of table) {
      let acc = 0;
      const segs = keys.map((k, i) => ({ k, i, v: d[k], y0: acc, y1: (acc += d[k]) })).filter((s) => s.v > 0);
      segs.forEach((s, j) => {
        const isTop = j === segs.length - 1;
        const y0 = yy(s.y0), y1 = yy(s.y1);
        const gap = isTop ? 0 : 2;
        const h = Math.max(1, y0 - y1 - gap);
        gBars.append("path").attr("d", isTop ? topRounded(x(d.year) + off, y1, bw, h, 4) : `M${x(d.year) + off},${y1 + gap}h${bw}v${h}h${-bw}Z`)
          .attr("fill", colors[s.i]);
      });
    }
    const t = tip(container);
    svg.append("g").selectAll("rect").data(table).join("rect")
      .attr("x", (d) => x(d.year) - (x.step() - x.bandwidth()) / 2).attr("width", x.step())
      .attr("y", top).attr("height", plotH).attr("fill", "transparent")
      .attr("tabindex", 0).attr("aria-label", (d) => `${d.year}: ${d.total} ${valueWord}`)
      .on("pointermove focus", function (event, d) {
        hover.attr("x", x(d.year) - (x.step() - x.bandwidth()) / 2).attr("width", x.step()).attr("visibility", "visible");
        const [px, py] = event.type === "focus" ? [x(d.year), top + 20] : d3.pointer(event, container);
        t.show(px, py, `${d.total} ${valueWord}`, [String(d.year), ...keys.filter((k) => d[k] > 0).map((k) => `${keyLabel[k] || k}: ${d[k]}`)]);
      })
      .on("pointerleave blur", () => { hover.attr("visibility", "hidden"); t.hide(); });
    if (opts.onPick) {
      svg.selectAll("rect[tabindex]").style("cursor", "pointer").attr("role", "link")
        .on("click", (event, d) => opts.onPick(d.year))
        .on("keydown", (event, d) => { if (event.key === "Enter") opts.onPick(d.year); });
    }
  }

  Charts.studiesPerYear = function (container, rows, yearRange, onPick, layout = {}) {
    const years = d3.range(yearRange[0], yearRange[1] + 1);
    const counts = d3.rollup(rows, (v) => v.length, (r) => r.year, (r) => r.technique_family);
    stackedYears(container, {
      label: "Published studies per year by technique family",
      years, keys: FAMILIES, keyLabel: FAMILY_LABEL, colors: series().slice(0, 3), valueWord: "studies",
      plotH: layout.plotH || (container.clientWidth < 520 ? 210 : 300), tickStep: layout.tickStep,
      count: (yr, k) => (counts.get(yr) && counts.get(yr).get(k)) || 0,
      onPick,
    });
  };

  Charts.registrationsPerYear = function (container, rows, groups) {
    const dated = rows.filter((r) => /^\d{4}/.test(r.start_date || ""));
    const ys = dated.map((r) => +r.start_date.slice(0, 4));
    if (!ys.length) { container.replaceChildren(el("div", { class: "empty" }, "No dated studies match these filters.")); return; }
    const years = d3.range(Math.min(...ys), Math.max(...ys) + 1);
    const counts = d3.rollup(dated, (v) => v.length, (r) => +r.start_date.slice(0, 4), (r) => r.status_group);
    const keys = groups.filter((g) => g !== "Status not reported");
    stackedYears(container, {
      label: "Registered studies by start year and status",
      years, keys, keyLabel: {}, colors: series().slice(0, keys.length), valueWord: "studies",
      count: (yr, k) => (counts.get(yr) && counts.get(yr).get(k)) || 0,
    });
  };

  /* Scatter: reported performance against study size (participants, samples or spectra). Points only, no trend lines. */
  const SIZE = {
    participants: { key: "n_participants", word: "participants", axis: "Participants" },
    samples: { key: "n_samples", word: "samples", axis: "Samples" },
    spectra: { key: "n_spectra", word: "spectra", axis: "Spectra" },
  };
  Charts.SIZE = SIZE;
  Charts.performanceVsSize = function (container, rows, { metric, size, onPick }) {
    const isAuc = metric === "auc";
    const S = SIZE[size] || SIZE.participants;
    const val = (r) => (isAuc ? r.auc : r.balanced_accuracy);
    const n = (r) => r[S.key];
    const pts = rows.filter((r) => n(r) > 0 && val(r) != null);
    const label = `${isAuc ? "AUC" : "Balanced accuracy"} against number of ${S.word} for ${pts.length} studies`;
    const { svg, width } = frame(container, label);
    const colors = series();
    const color = (f) => colors[Math.max(0, FAMILIES.indexOf(f))];
    const ink = css("--ink"), surface = css("--sheet");
    const legendH = legend(svg, [
      ...FAMILIES.map((f) => ({ label: FAMILY_LABEL[f], mark: (g) => g.append("path").attr("d", d3.symbol(SHAPES[f], 70)()).attr("fill", color(f)) })),
      { label: "External cohort", mark: (g) => g.append("circle").attr("r", 6).attr("fill", "none").attr("stroke", ink).attr("stroke-width", 1.5) },
    ], width);
    if (!pts.length) {
      svg.attr("viewBox", `0 0 ${width} ${legendH + 40}`);
      container.append(el("div", { class: "empty" }, `No studies with this metric and a reported number of ${S.word} match the filters.`));
      return;
    }
    const vals = pts.map(val);
    const lo = isAuc ? Math.min(0.5, Math.floor(d3.min(vals) * 10) / 10) : Math.min(50, Math.floor(d3.min(vals) / 10) * 10);
    const hi = isAuc ? 1 : 100;
    const yTicks = d3.scaleLinear([lo, hi], [0, 1]).ticks(5);
    const tf = isAuc ? d3.format(".1f") : (d) => `${d}%`;
    const ml = measure(svg, yTicks.map(tf)) + 12;
    const top = legendH + 10, plotH = 250, H = top + plotH + 44;
    svg.attr("viewBox", `0 0 ${width} ${H}`).attr("width", width).attr("height", H);
    container.style.minHeight = `${H}px`;
    const nExt = d3.extent(pts, n);
    const x = d3.scaleLog([Math.max(1, nExt[0] * 0.8), nExt[1] * 1.25], [ml + 8, width - 12]);
    const y = d3.scaleLinear([lo, hi], [top + plotH, top]);
    svg.append("g").attr("class", "grid").selectAll("line").data(yTicks).join("line")
      .attr("x1", ml).attr("x2", width - 4).attr("y1", (d) => y(d)).attr("y2", (d) => y(d));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${ml - 6},0)`)
      .call(d3.axisLeft(y).tickValues(yTicks).tickFormat(tf).tickSize(0)).call(styleAxis)
      .call((g) => g.select(".domain").remove());
    const [d0, d1] = x.domain();
    const xt = [1, 3, 10, 30, 100, 300, 1000, 3000, 10000, 30000, 100000, 300000, 1000000].filter((v) => v >= d0 && v <= d1 && (width >= 560 || String(v)[0] === "1"));
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${top + plotH})`)
      .call(d3.axisBottom(x).tickValues(xt).tickFormat(d3.format(",")).tickSizeOuter(0)).call(styleAxis);
    svg.append("text").attr("x", width - 12).attr("y", H - 4).attr("text-anchor", "end").text(`${S.axis} (log scale)`);
    svg.append("text").attr("x", ml).attr("y", top - 2).attr("dy", "-0.4em").text(isAuc ? "AUC" : "Balanced accuracy");

    const P = pts.map((r) => ({ r, px: x(n(r)), py: y(val(r)) }));
    svg.append("g").selectAll("circle").data(P.filter((p) => p.r.validation_type === "External cohort")).join("circle")
      .attr("cx", (p) => p.px).attr("cy", (p) => p.py).attr("r", 8.5).attr("fill", "none").attr("stroke", ink).attr("stroke-width", 1.5);
    svg.append("g").selectAll("path").data(P).join("path")
      .attr("transform", (p) => `translate(${p.px},${p.py})`)
      .attr("d", (p) => d3.symbol(SHAPES[p.r.technique_family] || d3.symbolCircle, 70)())
      .attr("fill", (p) => color(p.r.technique_family)).attr("stroke", surface).attr("stroke-width", 2);
    const ring = svg.append("circle").attr("r", 11).attr("fill", "none").attr("stroke", ink).attr("stroke-width", 2).attr("visibility", "hidden").style("pointer-events", "none");
    const t = tip(container);
    const del = d3.Delaunay.from(P, (p) => p.px, (p) => p.py);
    const counts = (r) => [
      r.n_participants != null ? `${Site.fmt.int(r.n_participants)} participants` : "participants not reported",
      r.n_samples != null ? `${Site.fmt.int(r.n_samples)} samples` : "samples not reported",
      r.n_spectra != null ? `${Site.fmt.int(r.n_spectra)} spectra` : "spectra not reported",
    ].join(", ");
    let current = null;
    svg.append("rect").attr("x", ml).attr("y", top - 10).attr("width", width - ml).attr("height", plotH + 20).attr("fill", "transparent")
      .style("cursor", "pointer")
      .on("pointermove", (event) => {
        const [mx, my] = d3.pointer(event, svg.node());
        const p = P[del.find(mx, my)];
        if (!p || Math.hypot(p.px - mx, p.py - my) > 24) { current = null; ring.attr("visibility", "hidden"); t.hide(); return; }
        current = p;
        ring.attr("cx", p.px).attr("cy", p.py).attr("visibility", "visible");
        const [cx, cy] = d3.pointer(event, container);
        const r = p.r;
        t.show(cx, cy, isAuc ? `AUC ${Site.fmt.auc(r.auc)}` : `${Site.fmt.pct(r.balanced_accuracy)} balanced accuracy`, [
          `${r.first_author} ${r.year} (${r.id})`,
          r.condition && r.condition.length > 90 ? `${r.condition.slice(0, 88)}…` : r.condition,
          `${r.technique}, ${r.biofluid}`,
          counts(r),
          r.validation_type,
          onPick ? "Click to open the study" : "",
        ], color(r.technique_family));
      })
      .on("pointerleave", () => { current = null; ring.attr("visibility", "hidden"); t.hide(); })
      .on("click", () => { if (current && onPick) onPick(current.r.id); });
  };
})();

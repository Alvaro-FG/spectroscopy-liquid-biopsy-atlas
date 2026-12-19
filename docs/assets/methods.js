/* Methods page: quality notes, data dictionary, update history, contribution and citation text. */
(function () {
  "use strict";
  const el = Site.el;
  const TYPE = { id: "ID", text: "Text", int: "Whole number", year: "Year", pct: "Percentage (0-100)", auc: "AUC (0-1)",
    doi: "DOI", url: "Link", date: "Date", enum: "One value from a list", multi: "One or more values from a list",
    refs: "IDs of related records", list: "Several values" };

  Promise.all([Site.meta, Site.load("dictionary"), Site.load("changelog"), Site.load("stats"), Site.load("datasets")]).then(([m, dict, log, s]) => {
    const basis = s.papers.extraction_basis || {};
    const total = s.totals.papers;
    if (basis["Abstract only"]) {
      document.querySelector("[data-basis]").textContent =
        `${basis["Abstract only"]} of the ${total} published studies (${Math.round(100 * basis["Abstract only"] / total)}%) were extracted from the abstract only because the full text was not accessible`;
    }
    document.querySelector("[data-quality]").replaceChildren(...(m.quality_notes || []).map((q) => el("li", null, q)));

    const vocab = m.vocabularies || {};
    document.querySelector("[data-dict]").replaceChildren(...Object.entries(dict).map(([key, t]) => {
      const rows = t.columns.map((c) => el("tr", null,
        el("td", null, el("code", null, c.name)),
        el("td", null, TYPE[c.type] || c.type, c.vocab && vocab[c.vocab] ? el("span", { class: "id" }, vocab[c.vocab].join("; ")) : ""),
        el("td", null, c.required ? "Yes" : ""),
        el("td", null, c.description)));
      return el("details", { class: "dict" },
        el("summary", null, `${t.label} (${t.file})`),
        el("p", { class: "small muted", style: "margin:0 1rem 0.5rem" }, t.description),
        el("div", { style: "overflow-x:auto" }, el("table", { class: "data" },
          el("thead", null, el("tr", null, el("th", null, "Column"), el("th", null, "Type"), el("th", null, "Required"), el("th", null, "Meaning"))),
          el("tbody", null, ...rows))));
    }));

    document.querySelector("[data-history]").replaceChildren(...log.map((e) =>
      el("div", null, el("h3", null, Site.fmt.date(e.date) + (e.title ? ` (${e.title})` : "")), el("ul", null, ...e.items.map((i) => el("li", null, i))))));

    // the "Suggest a correction" text, with the GitHub and email links, is written into the page by scripts/build_pages.py
    const who = m.maintainers && m.maintainers.length ? `${m.maintainers.join(", ")}. ` : "";
    const where = m.site_url || m.repository_url || location.href.replace(/[^/]*$/, "");
    document.querySelector("[data-cite]").textContent =
      `${who}${m.title}, version ${m.version} (updated ${Site.fmt.date(m.last_updated)}). ${where}.${m.doi ? ` https://doi.org/${m.doi}.` : ""} Data licensed ${m.license_data}.`;
    if (location.hash) document.querySelector(location.hash)?.scrollIntoView();
  }).catch((e) => Site.fail(document.querySelector("[data-dict]"), e));
})();

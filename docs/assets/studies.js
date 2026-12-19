/* Published studies: filters, charts, table, details and CSV export. */
(function () {
  "use strict";
  const el = Site.el;
  const F = Site.fmt;

  Promise.all([Site.load("papers"), Site.load("datasets"), Site.meta]).then(([papers, datasets, meta]) => {
    const dsById = new Map(datasets.map((d) => [d.id, d]));
    const years = papers.map((p) => p.year);
    const yearRange = [Math.min(...years), Math.max(...years)];
    const count = (key, splitIt) => {
      const c = new Map();
      for (const p of papers) for (const v of splitIt ? Site.split(p[key]) : [p[key]]) c.set(v, (c.get(v) || 0) + 1);
      return c;
    };
    const dc = count("disease_category");
    const diseases = meta.vocabularies.disease_category.filter((d) => dc.has(d)).map((d) => [d, `${d} (${dc.get(d)})`]);
    const tc = count("technique", true);
    const techniques = [...tc.entries()].filter(([t]) => !t.startsWith("Other") && t !== "NR").sort((a, b) => b[1] - a[1])
      .map(([t, n]) => [t, `${t} (${n})`]);
    const bc = count("biofluid", true);
    const fluids = [...bc.entries()].filter(([b]) => !b.startsWith("Other") && b !== "NR").sort((a, b) => b[1] - a[1])
      .map(([b, n]) => [b, `${b} (${n})`]);
    const vc = count("validation_type");
    const validations = meta.vocabularies.validation_type.filter((v) => vc.has(v)).map((v) => [v, `${v} (${vc.get(v)})`]);

    const famTest = { "family:Raman": ["Raman", "Raman+IR"], "family:IR": ["IR", "Raman+IR"], "family:Raman+IR": ["Raman+IR"] };
    const filters = new Site.Filters(document.querySelector("[data-filters]"), [
      { key: "q", type: "search", label: "Search", placeholder: "Author, title, condition, instrument…",
        fields: ["id", "first_author", "title", "condition", "journal", "instrument", "biofluid", "technique", "country", "summary", "doi", "cohort"] },
      { key: "disease", type: "select", label: "Disease area", options: diseases, test: (r, v) => r.disease_category === v },
      { key: "technique", type: "select", label: "Technique",
        options: [["family:Raman", "Any Raman method"], ["family:IR", "Any infrared method"], ["family:Raman+IR", "Raman and infrared together"], ...techniques],
        test: (r, v) => (famTest[v] ? famTest[v].includes(r.technique_family) : Site.split(r.technique).includes(v)) },
      { key: "fluid", type: "select", label: "Biofluid", options: [...fluids, ["other", "Other fluids"]],
        test: (r, v) => (v === "other" ? Site.split(r.biofluid).some((b) => b.startsWith("Other")) : Site.split(r.biofluid).includes(v)) },
      { key: "validation", type: "select", label: "Validation", options: validations, test: (r, v) => r.validation_type === v },
      { key: "year", type: "range", label: "Published", options: Array.from({ length: yearRange[1] - yearRange[0] + 1 }, (_, i) => yearRange[0] + i),
        test: (r, a, b) => r.year >= +a && r.year <= +b },
      { key: "open", type: "check", label: "Open data only", test: (r) => r.data_availability === "Open" },
    ], update);

    const table = new Site.Table({
      container: document.querySelector("[data-table]"),
      label: "studies",
      defaultSort: { key: "year", dir: -1 },
      columns: [
        { key: "year", label: "Study", sortValue: (r) => r.year * 1000 + (999 - +r.id.slice(1)) / 1000,
          render: (r) => el("span", null, el("span", { class: "who" }, `${r.first_author} ${r.year}`), el("span", { class: "id" }, r.id)) },
        { key: "title", label: "Title", className: "title-cell", render: (r) => (r.doi || r.url ? el("a", { href: r.doi ? `https://doi.org/${r.doi}` : r.url, rel: "noopener" }, r.title) : r.title) },
        { key: "condition", label: "Condition", className: "wide" },
        { key: "biofluid", label: "Sample and method", render: (r) => el("span", null, r.biofluid, el("span", { class: "sub" }, r.technique)) },
        { key: "n_participants", label: "Participants", num: true, render: (r) => F.int(r.n_participants) },
        { key: "n_samples", label: "Samples", num: true, render: (r) => F.int(r.n_samples) },
        { key: "n_spectra", label: "Spectra", num: true, render: (r) => F.int(r.n_spectra) },
        { key: "validation_type", label: "Validation" },
        { key: "sensitivity", label: "Sens.", num: true, render: (r) => F.pct(r.sensitivity) },
        { key: "specificity", label: "Spec.", num: true, render: (r) => F.pct(r.specificity) },
        { key: "auc", label: "AUC", num: true, render: (r) => F.auc(r.auc) },
        { key: "data_availability", label: "Data", render: (r) => (r.data_availability === "Open"
          ? el("span", { class: "tag open" }, "Open") : el("span", { class: "tag" }, r.data_availability)) },
      ],
      detail: (r) => {
        const links = [
          ["This study's page", el("a", { href: `study/${r.id}.html` }, `study/${r.id}.html`)],
          r.doi ? ["Paper", Site.doiLink(r.doi)] : r.url ? ["Paper", Site.link(r.url, "Publisher page")] : null,
          r.oa_url ? ["Free full text", Site.link(r.oa_url)] : null,
          r.data_url ? ["Data", Site.link(r.data_url)] : null,
          r.code_url ? ["Code", Site.link(r.code_url)] : null,
        ].filter(Boolean);
        const ds = Site.split(r.linked_datasets).map((id) => dsById.get(id)).filter(Boolean);
        return Site.details([
          ["Summary", r.summary, { full: true, cls: "summary" }],
          ["Title", r.title, { full: true }],
          ["Journal", r.journal],
          ["Condition", r.condition],
          ["Cohort", r.cohort],
          ["Participants", r.n_participants != null ? F.int(r.n_participants) : "Not reported"],
          ["Samples", r.n_samples != null ? F.int(r.n_samples) : "Not reported"],
          ["Spectra", r.n_spectra != null ? F.int(r.n_spectra) : "Not reported"],
          ["How these were counted", [r.counts_basis, r.counts_note].filter(Boolean).join(". "), { full: true }],
          ["Country", r.country],
          ["Biofluid", [r.biofluid, r.biofluid_detail].filter(Boolean).join(": ")],
          ["Instrument", r.instrument],
          ["Excitation or spectral range", r.excitation_or_range],
          ["Sample preparation", [r.sample_state && r.sample_state !== "NR" ? `${r.sample_state}.` : "", r.sample_prep_conditions].filter(Boolean).join(" ")],
          ["Preprocessing", r.preprocessing],
          ["Classifier", r.classifier],
          ["Validation", [r.validation_type, r.validation_detail].filter(Boolean).join(": ")],
          ["Performance reported per", r.classification_level],
          ["Results", r.performance_summary, { full: true }],
          ["Balanced accuracy", r.balanced_accuracy != null ? F.pct(r.balanced_accuracy) : ""],
          ["Data availability", r.data_availability],
          ["Open datasets", ds.length ? ds.map((d, i) => [i ? "; " : "", Site.link(d.url, d.name)]).flat() : ""],
          ["Registered study", r.registrations ? r.registrations.map((t, i) => [i ? ", " : "", el("a", { href: `ongoing.html?id=${t.id}` }, t.registry_id)]).flat() : ""],
          ["Related efforts", r.efforts ? r.efforts.map((t, i) => [i ? "; " : "", el("a", { href: `ongoing.html?id=${t.id}` }, t.name)]).flat() : ""],
          ["Extracted from", r.extraction_basis],
          ["Notes", r.notes, { full: true }],
          ["Independent check", r.spot_check],
          ["Links", links.map(([k, v], i) => [i ? "; " : "", `${k}: `, v]).flat(), { full: true }],
          ["Added", F.date(r.added)],
        ]);
      },
    });

    let metric = Site.params.get("metric") === "auc" ? "auc" : "ba";
    const segs = document.querySelectorAll("[data-metric] button");
    segs.forEach((b) => {
      b.setAttribute("aria-pressed", String(b.dataset.m === metric));
      b.addEventListener("click", () => {
        metric = b.dataset.m;
        segs.forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
        Site.params.set({ metric: metric === "auc" ? "auc" : "" });
        drawCharts();
      });
    });

    let size = Charts.SIZE[Site.params.get("size")] ? Site.params.get("size") : "participants";
    const sizeSegs = document.querySelectorAll("[data-size] button");
    sizeSegs.forEach((b) => {
      b.setAttribute("aria-pressed", String(b.dataset.s === size));
      b.addEventListener("click", () => {
        size = b.dataset.s;
        sizeSegs.forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
        Site.params.set({ size: size === "participants" ? "" : size });
        drawCharts();
      });
    });

    let current = papers;
    const chartYears = document.querySelector('[data-chart="years"]');
    const chartPerf = document.querySelector('[data-chart="perf"]');
    function drawCharts() {
      Charts.studiesPerYear(chartYears, current, yearRange);
      Charts.performanceVsSize(chartPerf, current, { metric, size, onPick: (id) => table.reveal(id) });
    }
    function update() {
      current = filters.apply(papers);
      document.querySelector("[data-count]").textContent =
        current.length === papers.length ? `All ${papers.length} studies` : `${current.length} of ${papers.length} studies`;
      table.setRows(current);
      drawCharts();
    }
    update();
    const want = Site.params.get("id");
    if (want) table.reveal(want);

    document.querySelector("[data-download]").addEventListener("click", () => {
      Site.columns("papers").then((cols) => {
        Site.download(`biofluid-spectroscopy-studies-${current.length}.csv`, Site.toCSV(current, [...cols, "balanced_accuracy"]));
      });
    });
    let width = chartYears.clientWidth;
    new ResizeObserver(() => {
      if (Math.abs(chartYears.clientWidth - width) > 8) { width = chartYears.clientWidth; drawCharts(); }
    }).observe(chartYears);
    matchMedia("(prefers-color-scheme: dark)").addEventListener("change", drawCharts);
  }).catch((e) => Site.fail(document.querySelector("[data-table]"), e));
})();

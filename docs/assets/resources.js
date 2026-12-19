/* Data and resources: downloads list and four searchable tables. */
(function () {
  "use strict";
  const el = Site.el;
  const F = Site.fmt;
  const DATA_CATS = ["Paper-linked clinical biofluid dataset", "Other clinical/biomedical dataset", "ML benchmark/collection"];
  const studyLink = (id) => (id ? el("a", { href: `studies.html?id=${id}` }, id) : "");
  const options = (rows, key) => {
    const c = new Map();
    for (const r of rows) c.set(r[key], (c.get(r[key]) || 0) + 1);
    return [...c.entries()].sort((a, b) => b[1] - a[1]).map(([k, n]) => [k, `${k} (${n})`]);
  };
  const block = (key, rows, filterDefs, tableOpts) => {
    const table = new Site.Table(Object.assign({ container: document.querySelector(`[data-table="${key}"]`), pageSize: 20 }, tableOpts));
    const filters = new Site.Filters(document.querySelector(`[data-filters="${key}"]`), filterDefs, () => table.setRows(filters.apply(rows)));
    table.setRows(filters.apply(rows));
    return table;
  };

  Promise.all([Site.meta, Site.load("downloads"), Site.load("stats"), Site.load("dictionary")]).then(([m, files, s, dict]) => {
    const size = (name) => (files.find((f) => f.file === name) || {}).bytes;
    const rows = [
      [m.xlsx, "Excel workbook (all tables)", "Every table with drop-down vocabularies and a summary sheet with live counts."],
      [m.zip, "All CSV files (ZIP)", "One CSV per table, the vocabularies and the data dictionary."],
      ["database.json", "All tables (JSON)", "One file with every table and the vocabularies, for programmatic use."],
    ];
    const tableKey = { "papers.csv": "papers", "registered_studies.csv": "registered_studies", "ongoing_efforts.csv": "ongoing_efforts",
      "aggregating_resources.csv": "aggregators", "datasets.csv": "datasets", "reviews.csv": "reviews", "leads.csv": "leads", "excluded.csv": "excluded" };
    for (const [file, key] of Object.entries(tableKey)) {
      rows.push([file, `${dict[key].label} (CSV, ${s.totals[key]} rows)`, dict[key].description]);
    }
    const item = ([file, label, what]) => el("li", null, el("a", { href: `downloads/${file}`, download: "" }, label),
      el("span", { class: "size" }, size(file) ? F.bytes(size(file)) : ""), el("span", { class: "what" }, what));
    const box = document.querySelector("[data-files]");
    box.replaceChildren(...rows.slice(0, 3).map(item));
    box.after(el("h3", { class: "files-head" }, "Single tables"), el("ul", { class: "files grid" }, ...rows.slice(3).map(item)));
  }).catch((e) => Site.fail(document.querySelector("[data-files]"), e));

  Promise.all([Site.load("datasets"), Site.load("aggregators"), Site.load("reviews")]).then(([datasets, aggs, reviews]) => {
    const data = datasets.filter((d) => DATA_CATS.includes(d.category));
    const libs = datasets.filter((d) => !DATA_CATS.includes(d.category));
    const dsDetail = (r) => Site.details([
      ["Description", r.description, { full: true, cls: "summary" }],
      ["Category", r.category],
      ["Modality", r.modality],
      ["Sample type", r.sample_type],
      ["Labels or target", r.clinical_target_or_labels],
      ["Size", r.size],
      ["Format", r.format],
      ["Host", r.host],
      ["Access", r.access],
      ["Licence", r.license],
      ["Paper", r.paper_doi ? Site.doiLink(r.paper_doi) : r.associated_paper],
      ["Study in the atlas", studyLink(r.paper_id)],
      ["Link", Site.link(r.url)],
      ["Link checked", r.link_checked],
    ]);
    block("ds", data, [
      { key: "dq", type: "search", label: "Search", placeholder: "Disease, technique, host…", fields: ["id", "name", "sample_type", "clinical_target_or_labels", "modality", "host", "description", "associated_paper"] },
      { key: "dcat", type: "select", label: "Kind", options: options(data, "category"), test: (r, v) => r.category === v },
    ], {
      label: "datasets", columns: [
        { key: "name", label: "Dataset", className: "title-cell", render: (r) => el("span", null, Site.link(r.url, r.name), el("span", { class: "id" }, r.id)) },
        { key: "sample_type", label: "Sample", className: "wide" },
        { key: "clinical_target_or_labels", label: "Labels", className: "wide" },
        { key: "size", label: "Size", className: "wide" },
        { key: "host", label: "Host" },
        { key: "access", label: "Access" },
        { key: "paper_id", label: "Study", render: (r) => studyLink(r.paper_id) },
      ], detail: dsDetail,
    });
    block("lib", libs, [
      { key: "lq", type: "search", label: "Search", placeholder: "Name, modality, molecule…", fields: ["id", "name", "modality", "sample_type", "description", "host"] },
      { key: "lcat", type: "select", label: "Kind", options: options(libs, "category"), test: (r, v) => r.category === v },
    ], {
      label: "resources", columns: [
        { key: "name", label: "Resource", className: "title-cell", render: (r) => el("span", null, Site.link(r.url, r.name), el("span", { class: "id" }, r.id)) },
        { key: "category", label: "Kind" },
        { key: "modality", label: "Modality" },
        { key: "size", label: "Size", className: "wide" },
        { key: "access", label: "Access" },
      ], detail: dsDetail,
    });
    block("syn", aggs, [
      { key: "sq", type: "search", label: "Search", placeholder: "Disease, technique, author…", fields: ["id", "name", "title", "first_author", "techniques", "biofluids", "diseases", "description"] },
      { key: "stype", type: "select", label: "Kind", options: options(aggs, "resource_type"), test: (r, v) => r.resource_type === v },
    ], {
      label: "resources", defaultSort: { key: "year", dir: -1 }, columns: [
        { key: "name", label: "Name", className: "title-cell", render: (r) => el("span", null, Site.link(r.url, r.name), el("span", { class: "id" }, r.id)) },
        { key: "resource_type", label: "Kind" },
        { key: "year", label: "Year", num: true },
        { key: "n_studies_aggregated", label: "Studies", num: true, render: (r) => F.int(r.n_studies_aggregated) },
        { key: "pooled_performance", label: "Pooled result", className: "wide" },
        { key: "study_level_data_available", label: "Per-study data" },
        { key: "access", label: "Access" },
      ],
      detail: (r) => Site.details([
        ["Description", r.description, { full: true, cls: "summary" }],
        ["Title", r.title, { full: true }],
        ["Authors and journal", [r.first_author, r.journal_or_host].filter(Boolean).join(", ")],
        ["DOI", Site.doiLink(r.doi)],
        ["Techniques", r.techniques],
        ["Biofluids", r.biofluids],
        ["Diseases", r.diseases],
        ["Datasets or spectra", r.n_datasets_or_spectra],
        ["Search period", r.search_period],
        ["Risk-of-bias tool", r.risk_of_bias_tool],
        ["Registration", r.registration],
        ["Per-study data", r.data_url ? Site.link(r.data_url, r.study_level_data_available) : r.study_level_data_available],
        ["Overlap with the atlas", r.overlap_note, { full: true }],
        ["Other sources", Site.split(r.sources).map((x, i) => [i ? "; " : "", Site.link(x)]).flat(), { full: true }],
        ["Read from", r.verified_from],
        ["Notes", r.notes, { full: true }],
      ]),
    });
    block("rev", reviews, [
      { key: "rq", type: "search", label: "Search", placeholder: "Title, author, topic…", fields: ["id", "title", "first_author", "journal", "scope"] },
      { key: "rtype", type: "select", label: "Kind", options: options(reviews, "type"), test: (r, v) => r.type === v },
    ], {
      label: "papers", defaultSort: { key: "year", dir: -1 }, columns: [
        { key: "year", label: "Year", num: true },
        { key: "first_author", label: "First author", render: (r) => el("span", null, el("span", { class: "who" }, r.first_author || ""), el("span", { class: "id" }, r.id)) },
        { key: "title", label: "Title", className: "title-cell", render: (r) => (r.doi ? el("a", { href: `https://doi.org/${r.doi}`, rel: "noopener" }, r.title) : Site.link(r.url, r.title)) },
        { key: "type", label: "Kind" },
        { key: "journal", label: "Journal", className: "wide" },
      ],
      detail: (r) => Site.details([
        ["Scope", r.scope, { full: true, cls: "summary" }],
        ["Journal", r.journal],
        ["DOI", Site.doiLink(r.doi)],
        ["Free full text", Site.link(r.oa_url)],
      ]),
    });
    if (location.hash) document.querySelector(location.hash)?.scrollIntoView();
  }).catch((e) => Site.fail(document.querySelector('[data-table="ds"]'), e));
})();

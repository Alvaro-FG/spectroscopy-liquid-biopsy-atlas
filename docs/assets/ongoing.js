/* Ongoing work: registered studies (filters, chart, table) and other efforts (filters, table). */
(function () {
  "use strict";
  const el = Site.el;
  const F = Site.fmt;
  const want = Site.params.get("id");

  const paperLinks = (ids) => Site.split(ids).map((id, i) => [i ? ", " : "", el("a", { href: `studies.html?id=${id}` }, id)]).flat();
  const counted = (rows, key, order) => {
    const c = new Map();
    for (const r of rows) c.set(r[key], (c.get(r[key]) || 0) + 1);
    const keys = order ? order.filter((k) => c.has(k)) : [...c.keys()].sort((a, b) => c.get(b) - c.get(a));
    return keys.map((k) => [k, `${k} (${c.get(k)})`]);
  };
  const famTest = { "family:Raman": ["Raman", "Raman+IR"], "family:IR": ["IR", "Raman+IR"] };

  Promise.all([Site.load("registered"), Site.load("efforts"), Site.meta]).then(([regs, efforts, meta]) => {
    const groups = meta.vocabularies.status_group;
    const n = (g) => regs.filter((r) => r.status_group === g).length;
    const formal = regs.filter((r) => !/not a trial registry/.test(r.registry)).length;
    document.querySelector("[data-lead]").textContent =
      `${regs.length} clinical studies using biofluid spectroscopy are on public records (${formal} in trial registries). ` +
      `${n("Planned or recruiting")} are recruiting or about to start, ${n("Completed")} have finished and ` +
      `${n("Unknown (not updated)")} are past their expected end with no update. Below them are ${efforts.length} other efforts: ` +
      `companies, regulatory decisions, funded projects, networks and cohorts.`;

    /* registered studies */
    const countries = (() => {
      const c = new Map();
      for (const r of regs) for (const k of Site.split(r.country)) c.set(k, (c.get(k) || 0) + 1);
      return [...c.entries()].sort((a, b) => b[1] - a[1]).map(([k, v]) => [k, `${k} (${v})`]);
    })();
    const fReg = new Site.Filters(document.querySelector('[data-filters="reg"]'), [
      { key: "q", type: "search", label: "Search", placeholder: "Title, condition, sponsor, ID…",
        fields: ["id", "registry_id", "acronym", "title", "condition", "sponsor", "country", "summary", "biofluid", "technique"] },
      { key: "status", type: "select", label: "Status", options: counted(regs, "status_group", groups), test: (r, v) => r.status_group === v },
      { key: "technique", type: "select", label: "Technique",
        options: [["family:Raman", "Any Raman method"], ["family:IR", "Any infrared method"]],
        test: (r, v) => famTest[v].includes(r.technique_family) },
      { key: "disease", type: "select", label: "Disease area", options: counted(regs, "disease_category", meta.vocabularies.disease_category), test: (r, v) => r.disease_category === v },
      { key: "country", type: "select", label: "Country", options: countries, test: (r, v) => Site.split(r.country).includes(v) },
    ], updateReg);
    const tReg = new Site.Table({
      container: document.querySelector('[data-table="reg"]'),
      label: "registered studies",
      defaultSort: { key: "start_date", dir: -1 },
      columns: [
        { key: "registry_id", label: "Registry ID", render: (r) => el("span", null,
          el("a", { href: r.url, rel: "noopener", class: "who" }, r.registry_id), el("span", { class: "id" }, `${r.id}, ${r.registry.replace(/ \(not a trial registry\)/, "")}`)) },
        { key: "title", label: "Title", className: "title-cell", render: (r) => (r.acronym ? `${r.acronym}: ${r.title}` : r.title) },
        { key: "biofluid", label: "Sample and method", render: (r) => el("span", null, r.biofluid, el("span", { class: "sub" }, r.technique)) },
        { key: "target_enrolment", label: "Target size", num: true, render: (r) => F.int(r.target_enrolment) },
        { key: "status_group", label: "Status", render: (r) => el("span", { class: "status", "data-g": r.status_group }, r.status_group) },
        { key: "start_date", label: "Start and end", sortValue: (r) => (r.start_date && r.start_date !== "NR" ? r.start_date : ""),
          render: (r) => el("span", null, F.date(r.start_date) || "Start not given", el("span", { class: "sub" }, r.completion_date && r.completion_date !== "NR" ? `to ${F.date(r.completion_date)}` : "")) },
        { key: "sponsor", label: "Sponsor and country", className: "wide", render: (r) => el("span", null, r.sponsor, el("span", { class: "sub" }, r.country)) },
      ],
      detail: (r) => Site.details([
        ["Summary", r.summary, { full: true, cls: "summary" }],
        ["Condition", r.condition],
        ["Registered status", r.status],
        ["Design", [r.study_type, r.design].filter((x) => x && x !== "NR").join(": ")],
        ["Purpose", r.purpose],
        ["Role of spectroscopy", r.spectroscopy_role],
        ["Enrolment", r.target_enrolment != null ? `${F.int(r.target_enrolment)}${r.enrolment_type && r.enrolment_type !== "NR" ? ` (${r.enrolment_type.toLowerCase()})` : ""}` : ""],
        ["Sites", r.sites != null ? String(r.sites) : ""],
        ["Primary outcome", r.primary_outcome, { full: true }],
        ["Results on the registry", r.results_posted],
        ["Papers in the atlas", r.db_paper_ids ? paperLinks(r.db_paper_ids) : ""],
        ["Related publications", r.linked_publications && r.linked_publications !== "NR" ? r.linked_publications : "", { full: true }],
        ["Other identifiers", r.other_ids && r.other_ids !== "NR" ? r.other_ids : ""],
        ["Registry record", Site.link(r.url)],
        ["Page read", r.source_url && r.source_url !== r.url ? Site.link(r.source_url) : ""],
        ["Read from", r.verified_from],
        ["Registry last updated", F.date(r.last_update)],
        ["Last checked by us", F.date(r.last_checked)],
        ["Notes", r.notes, { full: true }],
      ]),
    });
    let regRows = regs;
    const chartReg = document.querySelector('[data-chart="reg"]');
    const drawReg = () => Charts.registrationsPerYear(chartReg, regRows, groups);
    function updateReg() {
      regRows = fReg.apply(regs);
      const undated = regRows.filter((r) => !/^\d{4}/.test(r.start_date || "")).length;
      document.querySelector("[data-regnote]").textContent =
        `Coloured by current status. ${undated ? `${undated} ${undated === 1 ? "study has" : "studies have"} no start date and ${undated === 1 ? "is" : "are"} not shown.` : ""}`;
      document.querySelector('[data-count="reg"]').textContent =
        regRows.length === regs.length ? `All ${regs.length} registered studies` : `${regRows.length} of ${regs.length} registered studies`;
      tReg.setRows(regRows);
      drawReg();
    }
    updateReg();

    /* efforts */
    const fEff = new Site.Filters(document.querySelector('[data-filters="eff"]'), [
      { key: "eq", type: "search", label: "Search", placeholder: "Name, organisation, disease…",
        fields: ["id", "name", "organisation", "country", "technique", "biofluid", "disease_focus", "description", "stage_or_status", "funding"] },
      { key: "type", type: "select", label: "Type", options: counted(efforts, "effort_type", meta.vocabularies.effort_type), test: (r, v) => r.effort_type === v },
    ], updateEff);
    const tEff = new Site.Table({
      container: document.querySelector('[data-table="eff"]'),
      label: "efforts",
      columns: [
        { key: "name", label: "Name", className: "title-cell", render: (r) => el("span", null, Site.link(r.url, r.name), el("span", { class: "id" }, r.id)) },
        { key: "effort_type", label: "Type" },
        { key: "organisation", label: "Organisation and country", className: "wide", render: (r) => el("span", null, r.organisation, el("span", { class: "sub" }, r.country)) },
        { key: "technique", label: "Technique" },
        { key: "disease_focus", label: "Focus", className: "wide" },
        { key: "stage_or_status", label: "Stage or status", className: "wide" },
      ],
      detail: (r) => Site.details([
        ["Description", r.description, { full: true, cls: "summary" }],
        ["Stage or status", r.stage_or_status, { full: true }],
        ["Key dates", r.key_dates],
        ["Funding", r.funding],
        ["Scale", r.scale],
        ["Biofluid", r.biofluid],
        ["Outputs", r.outputs && r.outputs !== "NR" ? r.outputs : "", { full: true }],
        ["Papers in the atlas", r.db_paper_ids ? paperLinks(r.db_paper_ids) : ""],
        ["Main link", Site.link(r.url)],
        ["Other sources", Site.split(r.sources).map((s, i) => [i ? "; " : "", Site.link(s)]).flat(), { full: true }],
        ["Confidence", r.confidence],
        ["Last checked", F.date(r.last_verified)],
        ["Notes", r.notes, { full: true }],
      ]),
    });
    let effRows = efforts;
    function updateEff() {
      effRows = fEff.apply(efforts);
      document.querySelector('[data-count="eff"]').textContent =
        effRows.length === efforts.length ? `All ${efforts.length} efforts` : `${effRows.length} of ${efforts.length} efforts`;
      tEff.setRows(effRows);
    }
    updateEff();

    if (want) {
      if (want.startsWith("T")) tReg.reveal(want);
      else if (want.startsWith("E")) tEff.reveal(want);
    }
    const dl = (rows, table, name) => Site.columns(table).then((cols) => Site.download(name, Site.toCSV(rows, cols)));
    document.querySelector('[data-download="reg"]').addEventListener("click", () => dl(regRows, "registered_studies", `registered-studies-${regRows.length}.csv`));
    document.querySelector('[data-download="eff"]').addEventListener("click", () => dl(effRows, "ongoing_efforts", `ongoing-efforts-${effRows.length}.csv`));
    let w = chartReg.clientWidth;
    new ResizeObserver(() => { if (Math.abs(chartReg.clientWidth - w) > 8) { w = chartReg.clientWidth; drawReg(); } }).observe(chartReg);
    matchMedia("(prefers-color-scheme: dark)").addEventListener("change", drawReg);
  }).catch((e) => Site.fail(document.querySelector('[data-table="reg"]'), e));
})();

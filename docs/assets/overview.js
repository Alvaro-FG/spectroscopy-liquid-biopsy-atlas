/* Overview page: published studies per year, live counts, downloads, latest update, citation. */
(function () {
  "use strict";
  const el = Site.el;

  /* Published studies per year by technique family, from 2010 to the current year, beside the introduction.
     Only published studies are counted: registered and ongoing studies are in other tables. Earlier studies and any
     already dated next year are counted in a note under the chart. Selecting a year opens that year's studies. */
  const yearChart = document.querySelector('[data-chart="years"]');
  if (yearChart && window.Charts) {
    Site.load("papers").then((papers) => {
      const first = 2010, last = new Date().getFullYear();
      const shown = papers.filter((p) => p.year >= first && p.year <= last);
      const before = papers.filter((p) => p.year < first).length, after = papers.filter((p) => p.year > last).length;
      document.querySelector("[data-years-total]").textContent = `${shown.length} studies published ${first}–${last}`;
      const left = [before ? `${before} earlier studies` : "", after ? `${after} already dated ${last + 1}` : ""].filter(Boolean);
      document.querySelector("[data-years-left]").textContent = left.length ? `${left.join(" and ")} are in the study list but not shown here.` : "";
      const open = (yr) => { location.href = `studies.html?year_from=${yr}&year_to=${yr}`; };
      // taller and narrower beside the text on wide screens; shorter on phones
      const draw = () => Charts.studiesPerYear(yearChart, shown, [first, last], open,
        { plotH: innerWidth >= 980 ? 340 : (innerWidth < 600 ? 230 : 280), tickStep: 4 });
      draw();
      let w = yearChart.clientWidth;
      new ResizeObserver(() => {
        if (Math.abs(yearChart.clientWidth - w) > 8) { w = yearChart.clientWidth; draw(); }
      }).observe(yearChart);
    });
  }

  Promise.all([Site.load("stats"), Site.meta, Site.load("downloads"), Site.load("changelog")]).then(([s, m, files, log]) => {
    const T = s.totals;
    document.querySelector("[data-lead]").textContent =
      `${T.papers} published studies (${s.papers.years[0]}–${s.papers.years[1]}), ${T.registered_studies} registered clinical studies ` +
      `and ${T.ongoing_efforts} other efforts. Updated monthly; last updated ${Site.fmt.date(s.last_updated)}.`;
    const set = (k, text) => document.querySelectorAll(`[data-count="${k}"]`).forEach((n) => (n.textContent = text));
    set("papers", `${T.papers} published studies`);
    set("registered", `${T.registered_studies} registered clinical studies`);
    set("efforts", `${T.ongoing_efforts} other efforts`);

    const size = (name) => (files.find((f) => f.file === name) || {}).bytes;
    const items = [
      [m.xlsx, "Excel workbook", "All tables in one workbook, with a summary sheet and the controlled vocabularies."],
      [m.zip, "CSV files (ZIP)", "One CSV per table, the vocabularies and the data dictionary."],
      ["database.json", "JSON", "All tables in one file, for programmatic use."],
    ];
    document.querySelector("[data-files]").replaceChildren(...items.map(([file, label, what]) =>
      el("li", null, el("a", { href: `downloads/${file}`, download: "" }, label),
        el("span", { class: "size" }, size(file) ? Site.fmt.bytes(size(file)) : ""), el("span", { class: "what" }, what))));

    const latest = log[0];
    document.querySelector("[data-log]").replaceChildren(latest
      ? el("div", null, el("h3", null, Site.fmt.date(latest.date) + (latest.title ? ` (${latest.title})` : "")),
        el("ul", null, ...latest.items.map((i) => el("li", null, i))),
        el("p", { class: "small" }, el("a", { href: "methods.html#history" }, "Full update history")))
      : el("p", { class: "muted" }, "No updates recorded yet."));

    const who = m.maintainers && m.maintainers.length ? `${m.maintainers.join(", ")}. ` : "";
    const where = m.site_url || m.repository_url || location.href.replace(/[^/]*$/, "");
    document.querySelector("[data-cite]").textContent =
      `${who}${m.title}, version ${m.version} (updated ${Site.fmt.date(m.last_updated)}). ${where}.${m.doi ? ` https://doi.org/${m.doi}.` : ""} Data licensed ${m.license_data}.`;
  }).catch((e) => Site.fail(document.querySelector("[data-log]"), e));
})();

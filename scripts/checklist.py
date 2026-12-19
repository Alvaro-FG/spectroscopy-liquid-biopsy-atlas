"""Write this month's update checklist to checklists/YYYY-MM.md.

Usage:  python scripts/checklist.py              (checklist for the current month)
        python scripts/checklist.py 2026-12      (for a given month)

The checklist lists the search window, the registered studies whose status should be re-checked,
completed studies still waiting for a results paper, efforts to re-verify, the leads backlog and a
random sample of records for the quarterly spot check. Work through it, then follow UPDATING.md.
"""
import random
import sys
from datetime import date

from dbio import ROOT, load_all, load_site, status_group


def months_between(a, b):
    try:
        ya, ma = int(a[:4]), int(a[5:7] or 1)
        yb, mb = int(b[:4]), int(b[5:7] or 1)
        return (yb - ya) * 12 + (mb - ma)
    except (ValueError, IndexError):
        return 99


def main():
    month = sys.argv[1] if len(sys.argv) > 1 else date.today().strftime("%Y-%m")
    today = date.today().isoformat()
    site = load_site()
    data = load_all()
    since = site.get("last_updated", "")
    lines = [f"# Update checklist for {month}", "",
             f"Generated {today}. Last published update: {since or 'unknown'}.", "",
             "Tick items as you go. When you finish, follow steps 6-9 of UPDATING.md "
             "(validate, changelog, build, push).", "",
             "## 1. Search window", "",
             f"- [ ] Literature, preprints and registries: from **{since or 'the last update'}** to **{today}**.",
             "- [ ] Run every saved search in UPDATING.md section 4, screen the hits and add new records.", ""]

    regs = data["registered_studies"]
    active = [r for r in regs if (r.get("status_group") or status_group(r.get("status"))) in
              ("Planned or recruiting", "Active, not recruiting", "Unknown (not updated)", "Status not reported")]
    active.sort(key=lambda r: (r.get("last_checked") or "", r["id"]))
    lines += ["## 2. Re-check registered studies that are still open", "",
              "Open the registry record, then update `status`, `completion_date`, `last_update` and "
              "`last_checked` in data/registered_studies.csv. If results are published, add the paper and "
              "link it in `db_paper_ids`.", "",
              "| Done | ID | Registry ID | Status | Completion | Last checked |", "|---|---|---|---|---|---|"]
    for r in active:
        lines.append(f"| [ ] | {r['id']} | [{r['registry_id']}]({r['url']}) | {r.get('status', '')} | "
                     f"{r.get('completion_date', '')} | {r.get('last_checked', '')} |")
    lines.append("")

    done = [r for r in regs if (r.get("status_group") or status_group(r.get("status"))) == "Completed"
            and not r.get("db_paper_ids")]
    lines += ["## 3. Completed studies with no linked paper", "",
              "Search for results (title words, acronym, registry ID, sponsor). Add the paper to papers.csv "
              "and its ID to `db_paper_ids`.", ""]
    lines += [f"- [ ] {r['id']} [{r['registry_id']}]({r['url']}): {r['title'][:110]}" for r in done]
    lines.append("")

    stale = [e for e in data["ongoing_efforts"]
             if e["effort_type"] in ("Company/product", "Regulatory/HTA milestone", "Funded research project",
                                     "Cohort/biobank with spectroscopy", "Preprint (not peer reviewed)")
             and months_between(e.get("last_verified") or "2000-01", month) >= 3]
    lines += ["## 4. Efforts to re-verify (not checked for 3+ months)", "",
              "Check the company, funder or registry page for news (approvals, launches, end of funding, "
              "a preprint now published). Update `stage_or_status` and `last_verified`.", ""]
    lines += [f"- [ ] {e['id']} [{e['name'][:90]}]({e['url']}) ({e['effort_type']}; last checked "
              f"{e.get('last_verified') or 'never'})" for e in stale]
    lines.append("")

    leads = data["leads"]
    lines += ["## 5. Leads backlog", "",
              f"{len(leads)} leads are waiting in data/leads.csv. Screen about 10 this month: add included ones "
              "to papers.csv (and delete them from leads.csv) and move rejected ones to excluded.csv with a reason.", ""]
    for ld in leads[:10]:
        label = ld.get("title") or ld.get("why", "")[:90]
        lines.append(f"- [ ] {label[:110]} ({ld.get('doi_or_url', '')})")
    lines.append("")

    rng = random.Random(int(month.replace("-", "")))
    pool = [("papers", p["id"], p.get("doi", "")) for p in data["papers"]] + \
           [("registered_studies", r["id"], r["url"]) for r in regs] + \
           [("aggregators", a["id"], a["url"]) for a in data["aggregators"]]
    sample = rng.sample(pool, min(10, len(pool)))
    lines += ["## 6. Spot check (every third month)", "",
              "Re-check these records against their sources. Fix errors, note the result in `spot_check` "
              "(papers) or `notes`, and update the quality note in data/site.json.", ""]
    lines += [f"- [ ] {t}: {i} ({link})" for t, i, link in sample]
    lines.append("")

    out = ROOT / "checklists" / f"{month}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}: {len(active)} registrations to re-check, {len(done)} completed without "
          f"a paper, {len(stale)} efforts to re-verify, {len(leads)} leads.")


if __name__ == "__main__":
    main()

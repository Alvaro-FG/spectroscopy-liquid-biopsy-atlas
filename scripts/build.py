"""Build the website data and downloads from the CSV files in data/.

Usage:  python scripts/build.py           (validates first; stops on errors)
        python scripts/build.py --force   (builds even if validation finds errors)

Writes:
  docs/data/*.json          data the web pages read
  docs/downloads/*          CSV, JSON, Excel and ZIP downloads
  docs/study/, docs/browse/ static pages for each study and topic, plus sitemap.xml and robots.txt (scripts/build_pages.py)
  DATA_DICTIONARY.md        column definitions (generated from scripts/schema.py)
  CITATION.cff              version, release date and links are kept in step with data/site.json
"""
import json
import re
import shutil
import sys
import zipfile
from collections import Counter
from datetime import date
from pathlib import Path

from build_pages import build as build_pages
from build_xlsx import build_workbook
from dbio import DATA, DOCS, ROOT, STATUS_GROUPS, load_all, load_site, load_vocab, split_multi, status_group, typed_rows
from schema import TABLES, column_spec
from validate import run as validate

SITE_FILES = {  # table -> JSON file the pages read
    "papers": "papers.json", "datasets": "datasets.json", "reviews": "reviews.json",
    "registered_studies": "registered.json", "ongoing_efforts": "efforts.json", "aggregators": "aggregators.json",
}
XLSX_NAME = "spectroscopic-liquid-biopsy-atlas.xlsx"
ZIP_NAME = "spectroscopic-liquid-biopsy-atlas-csv.zip"


def parse_changelog():
    path = ROOT / "CHANGELOG.md"
    if not path.exists():
        return []
    entries, cur = [], None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^##\s+(\d{4}-\d{2}-\d{2})\s*(.*)$", line)
        if m:
            cur = {"date": m.group(1), "title": m.group(2).strip(" ()-"), "items": []}
            entries.append(cur)
        elif cur and re.match(r"^\s*[-*]\s+", line):
            cur["items"].append(re.sub(r"^\s*[-*]\s+", "", line).strip())
        elif cur and cur["items"] and line.startswith("  ") and line.strip():
            cur["items"][-1] += " " + line.strip()
    return entries


def token_counts(rows, col):
    c = Counter()
    for r in rows:
        for t in split_multi(r.get(col)):
            c[t] += 1
    return dict(c.most_common())


def reproducible_zip(path, day):
    """Rewrite a ZIP-based file (the .xlsx or the .zip) with fixed timestamps taken from the release
    date, so that rebuilding unchanged data gives identical bytes and git only shows real changes."""
    stamp = (int(day[:4]), int(day[5:7]), int(day[8:10]), 0, 0, 0)
    iso = f"{day}T00:00:00Z".encode()
    with zipfile.ZipFile(path) as z:
        items = [(i.filename, z.read(i.filename)) for i in z.infolist()]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, blob in items:
            if name == "docProps/core.xml":
                blob = re.sub(rb"(<dcterms:(?:created|modified)[^>]*>)[^<]*", lambda m: m.group(1) + iso, blob)
            info = zipfile.ZipInfo(name, stamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            z.writestr(info, blob)


def update_citation(site, version, day):
    """Keep version, release date, links and DOI in CITATION.cff in step with data/site.json."""
    path = ROOT / "CITATION.cff"
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    fields = {"version": f'"{version}"', "date-released": day}
    if site.get("site_url"):
        fields["url"] = f'"{site["site_url"]}"'
    if site.get("repository_url"):
        fields["repository-code"] = f'"{site["repository_url"]}"'
    if site.get("doi"):
        fields["doi"] = f'"{site["doi"]}"'
    for key, value in fields.items():
        line = f"{key}: {value}"
        pattern = rf"^(?:# ?)?{re.escape(key)}:.*$"  # top-level key, possibly commented out
        if re.search(pattern, text, flags=re.M):
            text = re.sub(pattern, line, text, count=1, flags=re.M)
        else:
            text = text.rstrip("\n") + f"\n{line}\n"
    path.write_text(text, encoding="utf-8")


def write_dictionary(vocab):
    lines = ["# Data dictionary", "",
             "Generated from `scripts/schema.py` by `scripts/build.py`. Do not edit by hand.", "",
             "Conventions:",
             "- Several values in one cell are separated by `; ` (semicolon and space).",
             "- `NR` means not reported in the source that was read. Leave numeric cells blank when not reported.",
             "- Percentages are 0-100; AUC is 0-1. Dates are `YYYY-MM-DD` (or `YYYY-MM`, `YYYY`).",
             "- DOIs are written without the `https://doi.org/` prefix.",
             "- Vocabulary columns accept the values listed at the end; `Other: ...` is allowed in multi-value columns.", ""]
    for name, meta in TABLES.items():
        lines += [f"## {meta['label']} (`data/{meta['file']}`)", "", meta["description"], "",
                  "| Column | Type | Required | Description |", "|---|---|---|---|"]
        for col, typ, req, voc, desc in meta["columns"]:
            t = f"{typ} ({voc})" if voc else typ
            lines.append(f"| `{col}` | {t} | {'yes' if req else ''} | {desc} |")
        lines.append("")
    lines += ["## Vocabularies (`data/vocabularies.json`)", ""]
    for k, vals in vocab.items():
        lines.append(f"- **{k}**: " + "; ".join(vals))
    (ROOT / "DATA_DICTIONARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    errors, _ = validate(quiet=True)
    if errors and "--force" not in sys.argv:
        print("\nBuild stopped: fix the errors above (or run with --force).")
        sys.exit(1)

    site = load_site()
    vocab = load_vocab()
    data = load_all()
    last_updated = site.get("last_updated") or date.today().isoformat()
    version = last_updated[:7].replace("-", ".")
    release_day = (last_updated + "-01-01")[:10]

    # derived fields
    for r in data["registered_studies"]:
        if not r.get("status_group"):
            r["status_group"] = status_group(r.get("status"))
    regs_by_paper, efforts_by_paper = {}, {}
    for r in data["registered_studies"]:
        for pid in split_multi(r.get("db_paper_ids")):
            regs_by_paper.setdefault(pid, []).append({"id": r["id"], "registry_id": r["registry_id"]})
    for e in data["ongoing_efforts"]:
        for pid in split_multi(e.get("db_paper_ids")):
            efforts_by_paper.setdefault(pid, []).append({"id": e["id"], "name": e["name"]})

    out_data = DOCS / "data"
    out_dl = DOCS / "downloads"
    out_data.mkdir(parents=True, exist_ok=True)
    if out_dl.exists():
        shutil.rmtree(out_dl)
    out_dl.mkdir(parents=True)

    typed = {name: typed_rows(name, rows) for name, rows in data.items()}
    for p in typed["papers"]:
        if "sensitivity" in p and "specificity" in p:
            p["balanced_accuracy"] = round((p["sensitivity"] + p["specificity"]) / 2, 1)
        if p["id"] in regs_by_paper:
            p["registrations"] = regs_by_paper[p["id"]]
        if p["id"] in efforts_by_paper:
            p["efforts"] = efforts_by_paper[p["id"]]
    for name, fname in SITE_FILES.items():
        (out_data / fname).write_text(json.dumps(typed[name], ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    papers, regs = data["papers"], data["registered_studies"]
    totals = {name: len(rows) for name, rows in data.items()}
    stats = {
        "version": version,
        "last_updated": last_updated,
        "totals": totals,
        "papers": {
            "years": [min(int(p["year"]) for p in papers), max(int(p["year"]) for p in papers)],
            "disease_category": dict(Counter(p["disease_category"] for p in papers).most_common()),
            "technique_family": dict(Counter(p["technique_family"] for p in papers).most_common()),
            "technique": token_counts(papers, "technique"),
            "biofluid": token_counts(papers, "biofluid"),
            "validation_type": dict(Counter(p["validation_type"] for p in papers).most_common()),
            "classification_level": dict(Counter(p["classification_level"] for p in papers).most_common()),
            "extraction_basis": dict(Counter(p["extraction_basis"] for p in papers).most_common()),
            "data_availability": dict(Counter(p["data_availability"] for p in papers).most_common()),
            "open_data": sum(1 for p in papers if p.get("data_availability") == "Open"),
            "external_validation": sum(1 for p in papers if p.get("validation_type") == "External cohort"),
            "added_latest": sum(1 for p in papers if p.get("added", "")[:7] == last_updated[:7]),
        },
        "registered_studies": {
            "status_group": {g: sum(1 for r in regs if r["status_group"] == g) for g in STATUS_GROUPS},
            "technique_family": dict(Counter(r["technique_family"] for r in regs).most_common()),
            "formal_registrations": sum(1 for r in regs if "not a trial registry" not in r["registry"]),
        },
        "ongoing_efforts": {"effort_type": dict(Counter(e["effort_type"] for e in data["ongoing_efforts"]).most_common())},
        "aggregators": {"resource_type": dict(Counter(a["resource_type"] for a in data["aggregators"]).most_common())},
        "datasets": {"category": dict(Counter(d["category"] for d in data["datasets"]).most_common())},
    }
    (out_data / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")

    # downloads
    write_dictionary(vocab)
    for name, meta in TABLES.items():
        shutil.copyfile(DATA / meta["file"], out_dl / meta["file"])
    full = {"meta": {"title": site["title"], "version": version, "last_updated": last_updated,
                     "license": site.get("license_data"), "source": site.get("site_url") or site.get("repository_url")},
            "vocabularies": vocab}
    full.update({name: typed[name] for name in TABLES})
    (out_dl / "database.json").write_text(json.dumps(full, ensure_ascii=False, indent=1), encoding="utf-8")
    where = site.get("site_url") or site.get("repository_url") or "the project website"
    intro = (f"Version {version}, last updated {last_updated}. Source: {where}. Generated from the CSV files by "
             f"scripts/build.py; edit the CSV files, not this workbook. The records were gathered with the help of AI tools and may contain "
             f"errors: verify critical values against the original papers"
             + (f", and please report errors to {site['contact']}." if site.get("contact") else "."))
    notes = site.get("quality_notes", [])
    build_workbook(data, out_dl / XLSX_NAME, {"text": notes[0]} if notes else {},
                   {"text": notes[1]} if len(notes) > 1 else {}, intro)
    with zipfile.ZipFile(out_dl / ZIP_NAME, "w", zipfile.ZIP_DEFLATED) as z:
        for name, meta in TABLES.items():
            z.write(DATA / meta["file"], meta["file"])
        z.write(DATA / "vocabularies.json", "vocabularies.json")
        z.write(ROOT / "DATA_DICTIONARY.md", "DATA_DICTIONARY.md")
        if (ROOT / "LICENSE-DATA.md").exists():
            z.write(ROOT / "LICENSE-DATA.md", "LICENSE-DATA.md")
    for name in (XLSX_NAME, ZIP_NAME):
        reproducible_zip(out_dl / name, release_day)
    manifest = [{"file": f.name, "bytes": f.stat().st_size} for f in sorted(out_dl.iterdir())]
    (out_data / "downloads.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")

    meta = dict(site)
    meta.update({"version": version, "last_updated": last_updated, "xlsx": XLSX_NAME, "zip": ZIP_NAME,
                 "vocabularies": vocab})
    (out_data / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (out_data / "changelog.json").write_text(json.dumps(parse_changelog(), ensure_ascii=False, indent=1), encoding="utf-8")
    dictionary = {name: {"label": m["label"], "file": m["file"], "description": m["description"],
                         "columns": [{"name": c[0], "type": c[1], "required": c[2], "vocab": c[3], "description": c[4]}
                                     for c in m["columns"]]}
                  for name, m in TABLES.items()}
    (out_data / "dictionary.json").write_text(json.dumps(dictionary, ensure_ascii=False, indent=1), encoding="utf-8")

    changelog = parse_changelog()
    pages = build_pages(site, typed, version, last_updated, stats, changelog, XLSX_NAME, ZIP_NAME)
    update_citation(site, version, release_day)

    print(f"\nBuilt version {version} ({last_updated}): " + ", ".join(f"{k} {v}" for k, v in totals.items()))
    print(f"Website data in {out_data.relative_to(ROOT)}, downloads in {out_dl.relative_to(ROOT)}.")
    print("Static pages: " + ", ".join(f"{k} {v}" for k, v in pages.items())
          + ("" if site.get("site_url") else " (set site_url in data/site.json to add canonical links and the sitemap)"))


if __name__ == "__main__":
    main()

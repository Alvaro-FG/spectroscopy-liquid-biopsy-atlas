"""Check the database CSV files for errors before building the website.

Usage:  python scripts/validate.py          (exit code 1 if there are errors)
        python scripts/validate.py --quiet  (errors and the summary only)

Errors must be fixed. Warnings are worth a look but do not stop the build.
"""
import json
import re
import sys
from collections import Counter
from datetime import date

from dbio import DOCS, load_all, load_vocab, read_table, split_multi, status_group
from schema import TABLES, column_names, column_spec

DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")
DATE_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
THIS_YEAR = date.today().year


def run(quiet=False):
    errors, warnings = [], []
    vocab = load_vocab()
    data = load_all()
    ids = {name: {r.get("id") for r in rows if r.get("id")} for name, rows in data.items()}

    def err(table, row_no, msg):
        errors.append(f"{TABLES[table]['file']} row {row_no}: {msg}")

    def warn(table, row_no, msg):
        warnings.append(f"{TABLES[table]['file']} row {row_no}: {msg}")

    for name, meta in TABLES.items():
        header, rows = read_table(name)
        expected = column_names(name)
        missing = [c for c in expected if c not in header]
        extra = [c for c in header if c not in expected]
        if missing:
            errors.append(f"{meta['file']}: missing columns {missing}")
        if extra:
            warnings.append(f"{meta['file']}: extra columns {extra} are ignored by the website")
        spec = column_spec(name)
        seen_ids = Counter(r.get("id") for r in rows if r.get("id"))
        for i, r in enumerate(rows, start=2):  # row 1 is the header
            rid = r.get("id") or r.get("title", "")[:40]
            for col, s in spec.items():
                v = r.get(col, "")
                if s["required"] and v == "":
                    err(name, i, f"{rid}: '{col}' is required")
                    continue
                if v == "" or (v == "NR" and s["type"] not in ("id", "enum", "multi")):
                    continue
                t = s["type"]
                if t == "id":
                    if not re.match(rf"^{meta['id_prefix']}\d{{3,}}$", v):
                        err(name, i, f"ID '{v}' should be {meta['id_prefix']} followed by at least three digits")
                    elif seen_ids[v] > 1:
                        err(name, i, f"ID '{v}' is used more than once")
                elif t in ("int", "year"):
                    try:
                        n = int(float(v.replace(",", "")))
                        if t == "year" and not 1950 <= n <= THIS_YEAR + 1:
                            err(name, i, f"{rid}: year {v} is out of range")
                        if t == "int" and n < 0:
                            err(name, i, f"{rid}: '{col}' cannot be negative")
                    except ValueError:
                        err(name, i, f"{rid}: '{col}' should be a whole number, got '{v}'")
                elif t == "pct":
                    try:
                        x = float(v)
                        if not 0 <= x <= 100:
                            err(name, i, f"{rid}: '{col}' should be a percentage 0-100, got {v}")
                        elif 0 < x <= 1:
                            warn(name, i, f"{rid}: '{col}' = {v} looks like a fraction; percentages are 0-100")
                    except ValueError:
                        err(name, i, f"{rid}: '{col}' should be a number, got '{v}'")
                elif t == "auc":
                    try:
                        x = float(v)
                        if not 0 <= x <= 1:
                            err(name, i, f"{rid}: AUC should be between 0 and 1, got {v}")
                    except ValueError:
                        err(name, i, f"{rid}: AUC should be a number, got '{v}'")
                elif t == "doi":
                    if v.lower().startswith("http"):
                        err(name, i, f"{rid}: DOI should not include https://doi.org/ ({v})")
                    elif not DOI_RE.match(v):
                        warn(name, i, f"{rid}: '{col}' does not look like a DOI ({v})")
                elif t == "url":
                    if not v.startswith(("http://", "https://")):
                        err(name, i, f"{rid}: '{col}' should start with http:// or https:// ({v[:60]})")
                elif t == "date":
                    if v != "NR" and not DATE_RE.match(v):
                        err(name, i, f"{rid}: '{col}' should be YYYY, YYYY-MM or YYYY-MM-DD, got '{v}'")
                elif t == "enum":
                    if v not in vocab[s["vocab"]]:
                        err(name, i, f"{rid}: '{col}' value '{v}' is not in the '{s['vocab']}' vocabulary")
                elif t == "multi":
                    for tok in split_multi(v):
                        if tok != "NR" and not tok.startswith("Other:") and tok not in vocab[s["vocab"]]:
                            err(name, i, f"{rid}: '{col}' value '{tok}' is not in the '{s['vocab']}' vocabulary "
                                         f"(use 'Other: ...' for anything new)")
                elif t == "refs":
                    for ref in split_multi(v):
                        if ref not in ids[s["vocab"]]:
                            err(name, i, f"{rid}: '{col}' refers to '{ref}', which is not in {TABLES[s['vocab']]['file']}")

    # table-specific checks
    for i, r in enumerate(data["datasets"], start=2):
        if not r.get("url"):
            warnings.append(f"datasets.csv row {i}: {r['id']} has no link")
    for i, r in enumerate(data["leads"], start=2):
        if not r.get("title") and not r.get("doi_or_url"):
            errors.append(f"leads.csv row {i}: needs a title or a DOI/link")
    dois = Counter(r["doi"].lower() for r in data["papers"] if r.get("doi"))
    for d, n in dois.items():
        if n > 1:
            errors.append(f"papers.csv: DOI {d} appears {n} times")
    regs = Counter(r["registry_id"].upper() for r in data["registered_studies"] if r.get("registry_id"))
    for d, n in regs.items():
        if n > 1:
            errors.append(f"registered_studies.csv: registry ID {d} appears {n} times")
    for i, r in enumerate(data["registered_studies"], start=2):
        g = status_group(r.get("status"))
        if r.get("status_group") and r["status_group"] != g:
            warnings.append(f"registered_studies.csv row {i}: {r['id']} status_group '{r['status_group']}' differs "
                            f"from the automatic grouping '{g}' of status '{r.get('status')}'")
    for i, p in enumerate(data["papers"], start=2):
        fam, tech = p.get("technique_family"), split_multi(p.get("technique"))
        raman = any(t in ("Raman", "Resonance Raman", "SERS", "SRS", "CARS", "TERS") for t in tech)
        ir = any(t in ("ATR-FTIR", "Transmission FTIR", "Transflection FTIR", "HT-FTIR", "FTIR microscopy/imaging",
                       "FTIR (mode NR)", "NIR", "QCL-IR", "O-PTIR", "AFM-IR", "Field-resolved IR") for t in tech)
        expect = "Raman+IR" if raman and ir else "Raman" if raman else "IR" if ir else None
        if expect and fam != expect:
            warnings.append(f"papers.csv row {i}: {p['id']} technique_family '{fam}' but techniques suggest '{expect}'")

    # summary with change since the last build
    counts = {name: len(rows) for name, rows in data.items()}
    prev = {}
    stats_path = DOCS / "data" / "stats.json"
    if stats_path.exists():
        prev = json.loads(stats_path.read_text(encoding="utf-8")).get("totals", {})
    if not quiet:
        for w in warnings:
            print("WARNING", w)
    for e in errors:
        print("ERROR  ", e)
    print("\nRecords:", ", ".join(
        f"{TABLES[n]['file'].replace('.csv', '')} {c}" + (f" ({c - prev[n]:+d})" if n in prev and c != prev[n] else "")
        for n, c in counts.items()))
    nxt = []
    for name, meta in TABLES.items():
        if meta["id_prefix"]:
            nums = [int(r["id"][1:]) for r in data[name] if re.match(rf"^{meta['id_prefix']}\d+$", r.get("id", ""))]
            nxt.append(f"{meta['id_prefix']}{(max(nums) + 1 if nums else 1):03d}")
    print("Next free IDs:", ", ".join(nxt))
    print(f"{len(errors)} error(s), {len(warnings)} warning(s).")
    return errors, warnings


if __name__ == "__main__":
    errs, _ = run(quiet="--quiet" in sys.argv)
    sys.exit(1 if errs else 0)

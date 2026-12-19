"""Reading and writing the database CSV files."""
import csv
import json
import re
from pathlib import Path

from schema import TABLES, column_names, column_spec

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DOCS = ROOT / "docs"

STATUS_GROUPS = ["Planned or recruiting", "Active, not recruiting", "Completed", "Unknown (not updated)",
                 "Stopped early or withdrawn", "Status not reported"]


def split_multi(value):
    """Split 'a; b (c; d); e' on semicolons that are not inside brackets."""
    out, depth, cur = [], 0, ""
    for ch in str(value or ""):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch == ";" and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [x.strip() for x in out if x.strip()]


def read_table(name):
    path = DATA / TABLES[name]["file"]
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        rows = [{k: (v or "").strip() for k, v in r.items() if k is not None} for r in reader]
    return header, rows


def write_table(name, rows):
    cols = column_names(name)
    path = DATA / TABLES[name]["file"]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])


def load_all():
    return {name: read_table(name)[1] for name in TABLES}


def load_vocab():
    return json.loads((DATA / "vocabularies.json").read_text(encoding="utf-8"))


def load_site():
    return json.loads((DATA / "site.json").read_text(encoding="utf-8"))


def status_group(status):
    """Group a registry status into one of STATUS_GROUPS."""
    t = (status or "").lower()
    if not t or t == "nr":
        return "Status not reported"
    if any(k in t for k in ("withdrawn", "terminated", "suspended", "stopped", "cancelled", "halt")):
        return "Stopped early or withdrawn"
    if "unknown" in t or "as reported in" in t:
        return "Unknown (not updated)"
    if "closed" in t:
        return "Active, not recruiting"
    if "complete" in t:
        return "Completed"
    if any(k in t for k in ("not yet recruiting", "not recruiting yet", "pending", "begins enrollment", "planned")):
        return "Planned or recruiting"
    if "active, not recruiting" in t or "active not recruiting" in t or "no longer recruiting" in t:
        return "Active, not recruiting"
    if re.search(r"\bnot recruiting\b", t):
        return "Active, not recruiting"
    if "recruiting" in t or "enrolling" in t or "open" in t:
        return "Planned or recruiting"
    if "ongoing" in t or "active" in t:
        return "Active, not recruiting"
    return "Status not reported"


def to_number(value, kind):
    if value in (None, "", "NR"):
        return None
    try:
        x = float(str(value).replace(",", ""))
    except ValueError:
        return value
    if kind in ("int", "year"):
        return int(x)
    return x


def typed_rows(name, rows):
    """Rows with numbers converted and empty fields dropped, for JSON output."""
    spec = column_spec(name)
    out = []
    for r in rows:
        o = {}
        for col, s in spec.items():
            v = r.get(col, "")
            if v == "":
                continue
            if s["type"] in ("int", "year", "pct", "auc"):
                v = to_number(v, s["type"])
                if v is None:
                    continue
            o[col] = v
        out.append(o)
    return out

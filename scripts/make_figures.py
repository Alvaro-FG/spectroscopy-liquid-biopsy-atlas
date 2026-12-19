"""Draw the database's figures as PNG (300 dpi) and PDF files.

    pip install matplotlib fonttools brotli      # once; fonttools and brotli are only for the IBM Plex fonts
    python scripts/build.py                      # the figures are drawn from docs/data/*.json
    python scripts/make_figures.py               # writes figures/*.png and figures/*.pdf

Colours, shapes and encodings match the website. Re-run after each monthly update.
"""
import json
import math
import random
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
OUT = ROOT / "figures"

INK, INK2, INK3, RULE, GRID = "#1d2935", "#4a5663", "#5f6a76", "#c9d0d6", "#e3e7ea"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]  # validated with the site palette
FAMILIES = ["Raman", "IR", "Raman+IR"]
FAMILY_LABEL = {"Raman": "Raman family", "IR": "Infrared family", "Raman+IR": "Raman and infrared"}
FAMILY_COLOR = dict(zip(FAMILIES, SERIES))
FAMILY_MARKER = {"Raman": "o", "IR": "^", "Raman+IR": "s"}


def setup_fonts():
    """Use IBM Plex Sans (as on the website) when it can be converted from the bundled woff2 files."""
    family = "DejaVu Sans"
    try:
        from fontTools.ttLib import TTFont
        cache = ROOT / "figures" / ".fonts"
        cache.mkdir(parents=True, exist_ok=True)
        for src in (ROOT / "docs" / "assets" / "fonts").glob("ibm-plex-sans-latin-*.woff2"):
            dst = cache / (src.stem + ".ttf")
            if not dst.exists():
                font = TTFont(src)
                font.flavor = None
                font.save(dst)
            font_manager.fontManager.addfont(str(dst))
        family = "IBM Plex Sans"
    except Exception as exc:  # fonttools or brotli missing: fall back quietly
        print(f"Using {family} ({exc.__class__.__name__}: install fonttools and brotli for IBM Plex Sans)")
    plt.rcParams.update({
        "font.family": family, "font.size": 9, "text.color": INK, "axes.labelcolor": INK2,
        "axes.edgecolor": RULE, "axes.linewidth": 0.8, "xtick.color": INK3, "ytick.color": INK3,
        "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "axes.titlesize": 11, "axes.titleweight": 600,
        "axes.titlelocation": "left", "axes.titlecolor": INK, "axes.titlepad": 10, "legend.fontsize": 8.5,
        "legend.frameon": False, "figure.facecolor": "white", "axes.facecolor": "white",
        "pdf.fonttype": 42, "svg.fonttype": "none", "savefig.dpi": 300,
    })


def split(value):
    if not value:
        return []
    out, depth, cur = [], 0, ""
    for ch in str(value):
        depth += ch == "("
        depth -= ch == ")"
        if ch == ";" and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    out.append(cur.strip())
    return [v for v in out if v]


def tidy(ax, grid="y"):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if grid == "y":
        ax.spines["left"].set_visible(False)
        ax.yaxis.grid(True, color=GRID, linewidth=0.8)
        ax.tick_params(axis="y", length=0)
    elif grid == "x":
        ax.spines["bottom"].set_visible(False)
        ax.xaxis.grid(True, color=GRID, linewidth=0.8)
        ax.tick_params(axis="x", length=0)
    ax.set_axisbelow(True)


def note(fig, text):
    fig._db_note = text  # placed under the axes, with their labels, when the figure is saved


def save(fig, name, made):
    text = getattr(fig, "_db_note", "")
    if text:
        import textwrap
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        ax = fig.axes[0]
        bb = ax.get_tightbbox(renderer).transformed(fig.transFigure.inverted())
        left = ax.get_position().x0 if ax.get_yticklabels() == [] else bb.x0
        fig.text(left, bb.y0 - 0.02, "\n".join(textwrap.wrap(text, 125)), ha="left", va="top", fontsize=7.5,
                 color=INK3, linespacing=1.4)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    made.append(name)


def family_legend(ax, loc="upper left", extra=()):
    handles = [Line2D([], [], marker=FAMILY_MARKER[f], linestyle="", markersize=6.5, markerfacecolor=FAMILY_COLOR[f],
                      markeredgecolor="white", label=FAMILY_LABEL[f]) for f in FAMILIES]
    ax.legend(handles=handles + list(extra), loc=loc, ncols=len(handles) + len(extra), handletextpad=0.3,
              columnspacing=1.2, bbox_to_anchor=(0, 1.0) if loc == "lower left" else None)


# ---------------------------------------------------------------------------------------------
def studies_per_year(P, version, made):
    years = sorted({p["year"] for p in P if p.get("year")})
    yrs = list(range(min(years), max(years) + 1))
    counts = Counter((p["year"], p["technique_family"]) for p in P if p.get("year"))
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    bottom = [0] * len(yrs)
    for f in FAMILIES:
        vals = [counts.get((y, f), 0) for y in yrs]
        ax.bar(yrs, vals, bottom=bottom, width=0.78, color=FAMILY_COLOR[f], label=FAMILY_LABEL[f],
               edgecolor="white", linewidth=0.8)
        bottom = [b + v for b, v in zip(bottom, vals)]
    tidy(ax)
    ax.set_xlim(yrs[0] - 0.8, yrs[-1] + 0.8)
    ax.set_ylabel("Published studies")
    ax.set_title(f"Published studies per year by technique family (n = {len(P)})")
    ax.legend(loc="upper left", ncols=3)
    ax.set_ylim(0, max(bottom) * 1.18)
    note(fig, f"Spectroscopic Liquid Biopsy Atlas, version {version}. The latest year is incomplete.")
    save(fig, "fig01_studies_per_year", made)


def perf_vs_size(P, version, made, metric):
    is_auc = metric == "auc"
    val = (lambda r: r.get("auc")) if is_auc else (lambda r: r.get("balanced_accuracy"))
    pts = [r for r in P if (r.get("n_participants") or 0) > 0 and val(r) is not None]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ext = [r for r in pts if r.get("validation_type") == "External cohort"]
    ax.scatter([r["n_participants"] for r in ext], [val(r) for r in ext], s=150, facecolors="none",
               edgecolors=INK, linewidths=1.1, zorder=2)
    for f in FAMILIES:
        s = [r for r in pts if r["technique_family"] == f]
        ax.scatter([r["n_participants"] for r in s], [val(r) for r in s], s=34, marker=FAMILY_MARKER[f],
                   color=FAMILY_COLOR[f], edgecolors="white", linewidths=0.8, zorder=3, alpha=0.95)
    ax.set_xscale("log")
    ticks = [v for v in (10, 30, 100, 300, 1000, 3000, 10000) if v <= max(r["n_participants"] for r in pts) * 1.3]
    ax.set_xticks(ticks, [f"{t:,}" for t in ticks])
    ax.minorticks_off()
    if is_auc:
        ax.set_ylim(min(0.5, math.floor(min(val(r) for r in pts) * 10) / 10), 1.01)
    else:
        lo = min(50, math.floor(min(val(r) for r in pts) / 10) * 10)
        ax.set_ylim(lo, 101)
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    tidy(ax)
    ax.set_xlabel("Participants (log scale)")
    ax.set_ylabel("AUC" if is_auc else "Balanced accuracy")
    name = "AUC" if is_auc else "Balanced accuracy"
    ax.set_title(f"{name} against number of participants ({len(pts)} studies)", pad=40)
    extra = [Line2D([], [], marker="o", linestyle="", markersize=9, markerfacecolor="none", markeredgecolor=INK,
                    label="External validation")]
    handles = [Line2D([], [], marker=FAMILY_MARKER[f], linestyle="", markersize=6.5, markerfacecolor=FAMILY_COLOR[f],
                      markeredgecolor="white", label=FAMILY_LABEL[f]) for f in FAMILIES]
    ax.legend(handles=handles + extra, loc="lower left", bbox_to_anchor=(0, 1.0), ncols=3, handletextpad=0.3,
              columnspacing=1.0, borderaxespad=0.2)
    what = ("AUC as reported" if is_auc else "Balanced accuracy is the mean of the reported sensitivity and specificity")
    note(fig, f"{what}; headline result from the most independent evaluation in each paper. Version {version}.")
    save(fig, "fig03_auc_vs_participants" if is_auc else "fig02_balanced_accuracy_vs_participants", made)


def registrations(T, groups, version, made):
    dated = [t for t in T if str(t.get("start_date", ""))[:4].isdigit()]
    ys = [int(t["start_date"][:4]) for t in dated]
    yrs = list(range(min(ys), max(ys) + 1))
    keys = [g for g in groups if g != "Status not reported"]
    counts = Counter((int(t["start_date"][:4]), t.get("status_group")) for t in dated)
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    bottom = [0] * len(yrs)
    for k, c in zip(keys, SERIES):
        vals = [counts.get((y, k), 0) for y in yrs]
        ax.bar(yrs, vals, bottom=bottom, width=0.78, color=c, label=k, edgecolor="white", linewidth=0.8)
        bottom = [b + v for b, v in zip(bottom, vals)]
    tidy(ax)
    ax.set_xticks(yrs[::1] if len(yrs) <= 18 else yrs[::2])
    ax.set_ylabel("Registered studies")
    ax.set_title(f"Registered clinical studies by start year and status ({len(dated)} of {len(T)} with a start date)",
                 pad=40)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncols=3, handletextpad=0.4, columnspacing=1.0,
              borderaxespad=0.2)
    ax.set_ylim(0, max(bottom) * 1.12)
    note(fig, f"Status as shown in the registry when last checked. Version {version}.")
    save(fig, "fig04_registered_studies_by_start_year", made)


def strip(P, version, made, name, title, key_fn, min_n=5, order=None, note_text=""):
    """Balanced accuracy by category: one dot per study, median as a bar, n beside each label."""
    groups = defaultdict(list)
    for r in P:
        if r.get("balanced_accuracy") is None:
            continue
        for k in key_fn(r):
            groups[k].append(r)
    cats = [c for c in (order or sorted(groups, key=lambda c: -len(groups[c]))) if len(groups.get(c, [])) >= min_n]
    if order is None:
        cats.sort(key=lambda c: -statistics.median(r["balanced_accuracy"] for r in groups[c]))
    fig, ax = plt.subplots(figsize=(7.2, max(2.6, 0.42 * len(cats) + 1.5)))
    rng = random.Random(7)
    for i, c in enumerate(cats):
        rows = groups[c]
        for f in FAMILIES:
            s = [r for r in rows if r["technique_family"] == f]
            ax.scatter([r["balanced_accuracy"] for r in s], [i + rng.uniform(-0.17, 0.17) for _ in s], s=22,
                       marker=FAMILY_MARKER[f], color=FAMILY_COLOR[f], edgecolors="white", linewidths=0.6,
                       alpha=0.9, zorder=3)
        m = statistics.median(r["balanced_accuracy"] for r in rows)
        ax.plot([m, m], [i - 0.32, i + 0.32], color=INK, linewidth=2.2, solid_capstyle="round", zorder=4)
    ax.set_yticks(range(len(cats)), [f"{c}  ({len(groups[c])})" for c in cats])
    ax.invert_yaxis()
    ax.set_xlim(left=min(45, min(r["balanced_accuracy"] for c in cats for r in groups[c]) - 3), right=101)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    tidy(ax, grid="x")
    ax.tick_params(axis="y", length=0, colors=INK2)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Balanced accuracy (mean of reported sensitivity and specificity)")
    ax.set_title(title, pad=26)
    extra = [Line2D([], [], color=INK, linewidth=2.2, label="Median")]
    handles = [Line2D([], [], marker=FAMILY_MARKER[f], linestyle="", markersize=6, markerfacecolor=FAMILY_COLOR[f],
                      markeredgecolor="white", label=FAMILY_LABEL[f]) for f in FAMILIES]
    ax.legend(handles=handles + extra, loc="lower left", bbox_to_anchor=(0, 1.0), ncols=4, handletextpad=0.3,
              columnspacing=1.0, borderaxespad=0.2)
    note(fig, f"{note_text}Numbers in brackets are studies with sensitivity and specificity reported"
              f"{'' if min_n <= 1 else f'; groups with fewer than {min_n} are not shown'}. Version {version}.")
    save(fig, name, made)


VALIDATION_GROUPS = [
    ("External cohort", ["External cohort"]),
    ("Independent test set", ["Independent test set"]),
    ("Cross-validation or repeated splits", ["Leave-one-patient-out CV", "Repeated random splits", "k-fold CV",
                                             "Leave-one-out CV"]),
    ("None (training data only)", ["None/training only"]),
    ("Unclear", ["Unclear"]),
]
VALIDATION_COLORS = ["#0d4a8f", "#2a78d6", "#8db8eb", "#d3dde8", "#a3abb3"]  # one blue ramp, grey for unclear


def validation_by_family(P, version, made):
    lookup = {v: g for g, vs in VALIDATION_GROUPS for v in vs}
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    rows = FAMILIES
    for i, f in enumerate(rows):
        s = [p for p in P if p["technique_family"] == f]
        c = Counter(lookup.get(p.get("validation_type"), "Unclear") for p in s)
        left = 0
        for (g, _), col in zip(VALIDATION_GROUPS, VALIDATION_COLORS):
            share = 100 * c.get(g, 0) / len(s)
            ax.barh(i, share, left=left, height=0.62, color=col, edgecolor="white", linewidth=1.2,
                    label=g if i == 0 else None)
            if share >= 7:
                ax.text(left + share / 2, i, f"{share:.0f}%", ha="center", va="center", fontsize=8,
                        color="white" if col in VALIDATION_COLORS[:2] else INK)
            left += share
    ax.set_yticks(range(len(rows)), [f"{FAMILY_LABEL[f]}  ({sum(p['technique_family'] == f for p in P)})"
                                     for f in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    tidy(ax, grid=None)
    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0, colors=INK2)
    ax.tick_params(axis="x", length=0)
    ax.set_title("Strongest validation reported, by technique family", pad=40)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncols=3, handletextpad=0.4, columnspacing=1.0,
              borderaxespad=0.2)
    note(fig, f"Share of published studies; numbers in brackets are studies. Version {version}.")
    save(fig, "fig10_validation_by_technique_family", made)


def disease_by_biofluid(P, version, made):
    fluids = [f for f, _ in Counter(t for p in P for t in split(p.get("biofluid"))
                                    if not t.startswith("Other")).most_common(9)]
    diseases = [d for d, _ in Counter(p.get("disease_category") for p in P).most_common(12)]
    grid = [[sum(1 for p in P if p.get("disease_category") == d and f in split(p.get("biofluid"))) for f in fluids]
            for d in diseases]
    top = max(max(r) for r in grid)
    fig, ax = plt.subplots(figsize=(7.6, 0.36 * len(diseases) + 2.2))
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("blue", ["#f2f6fb", "#2a78d6", "#0d3a70"])
    norm = matplotlib.colors.PowerNorm(0.5, vmin=0, vmax=top)
    for i, row in enumerate(grid):
        for j, v in enumerate(row):
            ax.add_patch(plt.Rectangle((j, i), 1, 1, facecolor=cmap(norm(v)) if v else "white",
                                       edgecolor="#e3e7ea", linewidth=1))
            if v:
                ax.text(j + 0.5, i + 0.5, str(v), ha="center", va="center", fontsize=8,
                        color="white" if norm(v) > 0.5 else INK)
    ax.set_xlim(0, len(fluids))
    ax.set_ylim(len(diseases), 0)
    ax.set_xticks([j + 0.5 for j in range(len(fluids))], fluids, rotation=35, ha="right")
    ax.set_yticks([i + 0.5 for i in range(len(diseases))], diseases)
    ax.tick_params(length=0, colors=INK2)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("Published studies by disease area and biofluid")
    note(fig, f"A study measuring several biofluids is counted under each. Most frequent 12 disease areas and "
              f"9 biofluids. Version {version}.")
    save(fig, "fig11_disease_area_by_biofluid", made)


def contact_sheet(made):
    from PIL import Image
    ims = [Image.open(OUT / f"{n}.png") for n in made]
    w = 1400
    ims = [im.resize((w, int(im.height * w / im.width))) for im in ims]
    cols = 2
    rows = [ims[i:i + cols] for i in range(0, len(ims), cols)]
    H = sum(max(im.height for im in r) for r in rows) + 40 * (len(rows) + 1)
    sheet = Image.new("RGB", (cols * w + 40 * (cols + 1), H), "white")
    y = 40
    for r in rows:
        x = 40
        for im in r:
            sheet.paste(im, (x, y))
            x += w + 40
        y += max(im.height for im in r) + 40
    sheet.save(OUT / "all_figures_overview.png")


def main():
    if not (DATA / "papers.json").exists():
        sys.exit("Run python scripts/build.py first.")
    setup_fonts()
    OUT.mkdir(exist_ok=True)
    P = json.loads((DATA / "papers.json").read_text(encoding="utf-8"))
    T = json.loads((DATA / "registered.json").read_text(encoding="utf-8"))
    meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
    version = meta.get("version", "")
    vocab = meta.get("vocab") or meta.get("vocabularies") or {}
    groups = vocab.get("status_group") or sorted({t.get("status_group") for t in T if t.get("status_group")})
    made = []
    studies_per_year(P, version, made)
    perf_vs_size(P, version, made, "balanced_accuracy")
    perf_vs_size(P, version, made, "auc")
    registrations(T, groups, version, made)
    strip(P, version, made, "fig05_balanced_accuracy_by_technique", "Balanced accuracy by technique",
          lambda r: [t for t in split(r.get("technique")) if not t.startswith("Other")])
    strip(P, version, made, "fig06_balanced_accuracy_by_validation", "Balanced accuracy by validation reported",
          lambda r: [r.get("validation_type", "Unclear")], min_n=3,
          order=["External cohort", "Independent test set", "Leave-one-patient-out CV", "Repeated random splits",
                 "k-fold CV", "Leave-one-out CV", "None/training only", "Unclear"])
    strip(P, version, made, "fig07_balanced_accuracy_by_classification_level",
          "Balanced accuracy by the level at which results are reported",
          lambda r: [r.get("classification_level", "Unclear")], min_n=1,
          order=["Patient/sample-level", "Spectrum-level", "Unclear"],
          note_text="Spectrum-level results can overstate accuracy when spectra from one person fall in both training "
                    "and test sets. ")
    strip(P, version, made, "fig08_balanced_accuracy_by_biofluid", "Balanced accuracy by biofluid",
          lambda r: [t for t in split(r.get("biofluid")) if not t.startswith("Other")])
    strip(P, version, made, "fig09_balanced_accuracy_by_disease_area", "Balanced accuracy by disease area",
          lambda r: [r.get("disease_category", "Other")], min_n=4)
    validation_by_family(P, version, made)
    disease_by_biofluid(P, version, made)
    contact_sheet(made)
    print(f"Wrote {len(made)} figures as PNG and PDF to {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()

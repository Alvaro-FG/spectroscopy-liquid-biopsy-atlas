"""Draw the preview image shown when a link to the site is shared (LinkedIn, X, Slack, email clients).

    python scripts/make_social_card.py      # writes docs/assets/social-card.png (1200 x 630)

Run it again only if the site's title or tagline in data/site.json changes. Needs matplotlib
(and fonttools + brotli for the IBM Plex typeface, as for make_figures.py).
"""
import json
from pathlib import Path

import numpy as np

from make_figures import INK, INK2, plt, setup_fonts

ROOT = Path(__file__).resolve().parents[1]
PLANE, SHEET, TRACE, RULE = "#eef1f3", "#fcfcfb", "#b3263e", "#d9dee3"
# Mid-IR bands of dried serum, as in the illustration on the home page: centre, height, half-width
BANDS = [(3290, 0.30, 120), (3070, 0.06, 45), (2960, 0.10, 13), (2925, 0.12, 13), (2875, 0.06, 11), (2855, 0.06, 9),
         (1740, 0.05, 12), (1650, 1.00, 27), (1545, 0.58, 24), (1452, 0.17, 18), (1398, 0.21, 16), (1310, 0.07, 22),
         (1240, 0.14, 22), (1160, 0.07, 18), (1080, 0.12, 24), (1030, 0.07, 16)]


def absorbance(nu):
    a = 0.015 + 0.00001 * (nu - 900)
    for c, hgt, w in BANDS:
        z = (nu - c) / w
        a = a + hgt * (0.6 * np.exp(-0.5 * z * z) + 0.4 / (1 + z * z))
    return a


def main():
    site = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
    setup_fonts()
    fig = plt.figure(figsize=(12, 6.3), dpi=100, facecolor=PLANE)
    fig.text(0.06, 0.82, site["title"], fontsize=46, fontweight=600, color=INK, va="top")
    fig.text(0.06, 0.65, site.get("tagline", ""), fontsize=21, color=INK2, va="top")
    ax = fig.add_axes([0.06, 0.13, 0.88, 0.36])
    ax.set_facecolor(SHEET)
    nu = np.arange(4000, 899, -2.0)
    ax.plot(nu, absorbance(nu), color=TRACE, lw=3.2, solid_joinstyle="round", solid_capstyle="round")
    ax.set_xlim(4000, 900)
    ax.set_ylim(0, absorbance(nu).max() * 1.12)
    ax.set_xticks([])
    ax.set_yticks([])
    for side in ax.spines.values():
        side.set_color(RULE)
    out = ROOT / "docs" / "assets" / "social-card.png"
    fig.savefig(out, dpi=100, facecolor=PLANE)
    print(f"Wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

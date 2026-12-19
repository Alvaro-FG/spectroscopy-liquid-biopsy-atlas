"""Generate the static, crawlable parts of the website. Called by build.py; do not run on its own.

Most of the site is drawn by JavaScript in the reader's browser. Search engines and AI assistants often
read only the HTML they are sent, so this script also writes the same information as plain HTML:

  docs/study/<id>.html     one page per published study
  docs/browse/*.html       topic pages (biofluid, disease area, condition, technique) and a topic index
  docs/sitemap.xml         every page (only when site_url is set in data/site.json)
  docs/robots.txt

It also refreshes the generated blocks inside the five hand-written pages. A block sits between
<!-- gen:NAME --> and <!-- /gen:NAME --> and is replaced on every build: the <head> metadata (title,
description, canonical link, social previews, structured data), the header, the footer, counts, and
static copies of the tables that JavaScript draws (hidden from readers whose browser runs JavaScript).
Edit the text around the blocks freely; edit the blocks here.

Topics are defined in BIOFLUIDS, DISEASES, CONDITIONS and TECHNIQUES below. A topic page is written when
it has at least MIN_TOPIC studies, so new pages appear by themselves as the data grows.
"""
import json
import re
import shutil
import statistics
from collections import Counter
from html import escape
from urllib.parse import quote

from dbio import DOCS, split_multi

MIN_TOPIC = 6          # studies needed for a condition or technique page
MIN_DISEASE = 4        # studies needed for a disease-area page
DATA_CATS = ["Paper-linked clinical biofluid dataset", "Other clinical/biomedical dataset", "ML benchmark/collection"]

NAV = [("studies.html", "Published studies", "studies"), ("ongoing.html", "Ongoing work", "ongoing"),
       ("resources.html", "Data and resources", "resources"), ("methods.html", "Methods", "methods")]
LOGO = ('<svg viewBox="0 0 36 20" aria-hidden="true"><path d="M1 17 L6 16 L9 12 L11 15 L14 15 L17 3 L19 13 L21 9 '
        'L23 15 L28 15 L30 12 L32 16 L35 17" fill="none" stroke="currentColor" stroke-width="1.8" '
        'stroke-linejoin="round" stroke-linecap="round"/></svg>')
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]

# Hand-written pages: title, description and which nav item is current.
PAGES = {
    "index.html": {
        "nav": None, "title": None,  # title: site title and tagline
        "description": None,         # description: site description
    },
    "studies.html": {
        "nav": "studies", "title": "Published Raman and infrared spectroscopy studies of human biofluids",
        "description": ("Search and download {papers} studies of Raman, SERS and infrared spectroscopy of serum, saliva, urine and "
                        "other biofluids for disease diagnosis."),
    },
    "ongoing.html": {
        "nav": "ongoing", "title": "Registered clinical studies of spectroscopic liquid biopsy",
        "description": ("{registered} registered clinical studies and {efforts} companies, projects and cohorts using Raman or "
                        "infrared spectroscopy of human biofluids for diagnosis."),
    },
    "resources.html": {
        "nav": "resources", "title": "Raman and infrared biofluid datasets, spectral libraries and reviews",
        "description": ("Download the atlas and find {datasets} spectral datasets and libraries, {aggregators} meta-analyses and "
                        "{reviews} reviews on Raman and infrared spectroscopy of biofluids."),
    },
    "methods.html": {
        "nav": "methods", "title": "Methods: scope, searches, extraction and checks",
        "description": ("How the atlas is compiled: what is included, how studies are found, extracted and checked, field "
                        "definitions, licence and update history."),
    },
}

# ---- topics ------------------------------------------------------------------------------------------
# slug, label, phrase completing "studies that used ...", the biofluid values that belong, interactive filter
BIOFLUIDS = [
    ("serum", "Serum", "Raman or infrared spectroscopy of serum", ["Serum"], "fluid=Serum"),
    ("plasma", "Plasma", "Raman or infrared spectroscopy of plasma", ["Plasma"], "fluid=Plasma"),
    ("whole-blood", "Whole blood, blood cells and dried blood spots",
     "Raman or infrared spectroscopy of whole blood, blood cells or dried blood",
     ["Whole blood", "Blood cells", "Dried blood spot", "Other: VAMS dried whole-blood microsample"], None),
    ("saliva", "Saliva and oral fluids", "Raman or infrared spectroscopy of saliva or other oral fluids",
     ["Saliva", "Gingival crevicular fluid", "Gargle/mouthwash"], None),
    ("urine", "Urine", "Raman or infrared spectroscopy of urine", ["Urine"], "fluid=Urine"),
    ("extracellular-vesicles", "Extracellular vesicles and exosomes",
     "Raman or infrared spectroscopy of extracellular vesicles isolated from biofluids", ["Extracellular vesicles"],
     "fluid=Extracellular%20vesicles"),
    ("respiratory-samples", "Swabs, sputum and respiratory samples",
     "Raman or infrared spectroscopy of nasal or throat swabs, sputum, lavage or other respiratory samples",
     ["Swab (nasal/NP/OP)", "Sputum", "BAL fluid", "Exhaled breath condensate", "Other: gastric aspirate"], None),
    ("cerebrospinal-fluid", "Cerebrospinal fluid", "Raman or infrared spectroscopy of cerebrospinal fluid", ["CSF"], "fluid=CSF"),
    ("other-biofluids", "Other biofluids",
     "Raman or infrared spectroscopy of other biofluids, such as synovial fluid, pleural effusions, tears, amniotic fluid and bile",
     None, None),  # None: every biofluid not covered above
]
DISEASES = {  # vocabulary value -> (slug, label, phrase)
    "Cancer": ("cancer", "Cancer", "cancer"),
    "Neurological": ("neurological", "Neurological disorders", "neurological disorders"),
    "Infectious – viral": ("viral-infections", "Viral infections", "viral infections"),
    "Infectious – bacterial/fungal": ("bacterial-and-fungal-infections", "Bacterial and fungal infections", "bacterial and fungal infections"),
    "Infectious – parasitic": ("parasitic-infections", "Parasitic infections", "parasitic infections"),
    "Sepsis/critical care": None,  # covered by the broader "Sepsis and bacteraemia" condition page
    "Renal/urological": ("kidney-and-urological", "Kidney and urological conditions", "kidney and urological conditions"),
    "Autoimmune/rheumatic/musculoskeletal": ("autoimmune-and-rheumatic", "Autoimmune, rheumatic and musculoskeletal disease",
                                             "autoimmune, rheumatic and musculoskeletal disease"),
    "Metabolic/endocrine": ("metabolic-and-endocrine", "Metabolic and endocrine disorders", "metabolic and endocrine disorders"),
    "Obstetric/gynaecological/reproductive": ("obstetric-and-gynaecological", "Obstetric, gynaecological and reproductive conditions",
                                              "obstetric, gynaecological and reproductive conditions"),
    "Hepatic/gastrointestinal": ("liver-and-gastrointestinal", "Liver and gastrointestinal disease", "liver and gastrointestinal disease"),
    "Cardiovascular": ("cardiovascular", "Cardiovascular disease", "cardiovascular disease"),
    "Oral/dental": ("oral-and-dental", "Oral and dental disease", "oral and dental disease"),
    "Psychiatric/neurodevelopmental": ("psychiatric-and-neurodevelopmental", "Psychiatric and neurodevelopmental conditions",
                                       "psychiatric and neurodevelopmental conditions"),
    "Respiratory": ("respiratory-disease", "Respiratory disease", "respiratory disease"),
    "Hematological (non-malignant)": ("blood-disorders", "Non-malignant blood disorders", "non-malignant blood disorders"),
    "Multi-condition/health screening": ("health-screening", "Multi-condition and health screening", "screening for several conditions"),
    "Ocular": ("eye-disease", "Eye disease", "eye disease"), "Other": None,
}
# slug, label, phrase, keyword pattern matched against each study's title and condition
CONDITIONS = [
    ("breast-cancer", "Breast cancer", "breast cancer", r"\bbreast\b"),
    ("lung-cancer", "Lung cancer", "lung cancer", r"\blung (cancer|carcinoma|adenocarcinoma|tumou?r|nodule)|nsclc|non-small[- ]cell"),
    ("colorectal-cancer", "Colorectal cancer", "colorectal cancer", r"colorectal|\bcolon (cancer|carcinoma)|rectal (cancer|carcinoma)|\bcrc\b"),
    ("prostate-cancer", "Prostate cancer", "prostate cancer", r"prostat\w* (cancer|carcinoma|adenocarcinoma)"),
    ("ovarian-cancer", "Ovarian cancer", "ovarian cancer", r"ovarian (cancer|carcinoma|tumou?r|malignan|neoplas)"),
    ("head-and-neck-cancer", "Oral, head and neck cancer", "oral, head and neck cancer",
     r"oral (squamous|cancer|carcinoma|potentially malignant)|\boscc\b|head and neck|nasopharyngeal (cancer|carcinoma)|laryn\w* (cancer|carcinoma)|oropharyn"),
    ("brain-tumours", "Brain tumours", "brain tumours", r"glioma|glioblastoma|brain (tumou?r|cancer)|meningioma|pituitary adenoma"),
    ("liver-cancer", "Liver and biliary cancer", "liver and biliary cancer", r"hepatocellular|liver cancer|\bhcc\b|cholangiocarcinoma"),
    ("bladder-cancer", "Bladder cancer", "bladder cancer", r"bladder (cancer|tumou?r|carcinoma)|urothelial"),
    ("gastric-cancer", "Gastric cancer", "gastric cancer", r"gastric (cancer|carcinoma|adenocarcinoma)|stomach cancer"),
    ("cervical-cancer", "Cervical cancer and precancer", "cervical cancer and precancer",
     r"cervical (cancer|carcinoma|intraepithelial|precancer|lesion)|\bcin\b"),
    ("blood-cancers", "Leukaemia, lymphoma and myeloma", "leukaemia, lymphoma and myeloma", r"leuka?emia|lymphoma|myeloma"),
    ("multi-cancer-detection", "Multi-cancer detection", "detecting several cancer types",
     r"multi-?cancer|pan-cancer|multiple cancer|several cancers|cancer types"),
    ("covid-19", "COVID-19", "COVID-19", r"covid|sars-cov-2"),
    ("tuberculosis", "Tuberculosis", "tuberculosis", r"tubercul|\btb\b"),
    ("viral-hepatitis", "Viral hepatitis", "viral hepatitis", r"hepatitis [bc]|\bhbv\b|\bhcv\b"),
    ("dengue", "Dengue", "dengue", r"dengue"),
    ("sepsis", "Sepsis and bacteraemia", "sepsis and bacteraemia", r"sepsis|septic|bacteraemia|bacteremia|bloodstream infection"),
    ("alzheimers-and-dementia", "Alzheimer's disease and dementia", "Alzheimer's disease and dementia",
     r"alzheimer|dementia|mild cognitive impairment"),
    ("parkinsons-disease", "Parkinson's disease", "Parkinson's disease", r"parkinson"),
    ("stroke", "Stroke", "stroke", r"\bstroke\b"),
    ("diabetes", "Diabetes", "diabetes", r"diabet"),
    ("kidney-disease", "Kidney disease", "kidney disease", r"chronic kidney|\bckd\b|nephropathy|glomerul|kidney (disease|injury)"),
    ("heart-disease", "Heart disease", "heart disease", r"heart failure|myocardial|coronary|cardiomyopath|atrial"),
    ("rheumatoid-arthritis", "Rheumatoid arthritis", "rheumatoid arthritis", r"rheumatoid"),
    ("lupus", "Lupus", "lupus", r"lupus|\bsle\b"),
    ("osteoarthritis", "Osteoarthritis", "osteoarthritis", r"osteoarthritis"),
    ("fibromyalgia", "Fibromyalgia", "fibromyalgia", r"fibromyalgia"),
    ("pregnancy-and-neonatal", "Pregnancy and neonatal conditions", "pregnancy and neonatal conditions",
     r"pre-?eclampsia|gestational|preterm|pregnan"),
    ("periodontal-disease", "Periodontal and peri-implant disease", "periodontal and peri-implant disease", r"periodont|peri-implant|gingivitis"),
]


def _ir_token(t):
    return t != "NIR" and ("IR" in t or "infrared" in t.lower())


# slug, label, phrase, test on a study, interactive filter
TECHNIQUES = [
    ("sers", "Surface-enhanced Raman spectroscopy (SERS)", "surface-enhanced Raman spectroscopy (SERS)",
     lambda p: "SERS" in split_multi(p.get("technique")), "technique=SERS"),
    ("raman", "Raman spectroscopy", "spontaneous Raman spectroscopy, including resonance Raman (SERS has its own page)",
     lambda p: any("raman" in t.lower() and t != "SERS" for t in split_multi(p.get("technique"))), None),
    ("infrared", "Mid-infrared and FTIR spectroscopy", "mid-infrared spectroscopy in any mode: ATR, transmission, high-throughput, "
     "microscopy, laser-based and other FTIR", lambda p: any(_ir_token(t) for t in split_multi(p.get("technique"))), None),
    ("atr-ftir", "ATR-FTIR spectroscopy", "attenuated total reflection FTIR (ATR-FTIR)",
     lambda p: "ATR-FTIR" in split_multi(p.get("technique")), "technique=ATR-FTIR"),
    ("ht-ftir", "High-throughput FTIR", "high-throughput (multi-well plate) FTIR",
     lambda p: "HT-FTIR" in split_multi(p.get("technique")), "technique=HT-FTIR"),
    ("near-infrared", "Near-infrared (NIR) spectroscopy", "near-infrared (NIR) spectroscopy",
     lambda p: "NIR" in split_multi(p.get("technique")), "technique=NIR"),
    ("raman-and-infrared", "Raman and infrared together", "both Raman and infrared spectroscopy on the same samples",
     lambda p: p.get("technique_family") == "Raman+IR", "technique=family%3ARaman%2BIR"),
]


# ---- small helpers --------------------------------------------------------------------------------------
def h(s):
    return escape("" if s is None else str(s), quote=True)


def fmt_date(iso):
    if not iso or iso == "NR":
        return iso or ""
    parts = str(iso).split("-")
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        return f"{MONTHS[int(parts[1]) - 1]} {parts[0]}"
    return f"{int(parts[2])} {MONTHS[int(parts[1]) - 1]} {parts[0]}"


def pct(v):
    if v is None or v == "":
        return ""
    v = float(v)
    return f"{v:.0f}%" if v.is_integer() else f"{v:.1f}%"


def auc(v):
    return "" if v is None or v == "" else f"{float(v):.2f}"


def num(n):
    return "" if n is None or n == "" else f"{int(n):,}"


def plural(n, one, many=None):
    return f"{n} {one if n == 1 else (many or one + 's')}"


def given(v):
    return v not in (None, "", "NR")


def headline(p):
    """The study's headline result in words."""
    parts = []
    if p.get("balanced_accuracy") is not None:
        parts.append(f"balanced accuracy {pct(p['balanced_accuracy'])} (sensitivity {pct(p['sensitivity'])}, "
                     f"specificity {pct(p['specificity'])})")
    elif p.get("accuracy") is not None:
        parts.append(f"accuracy {pct(p['accuracy'])}")
    elif p.get("sensitivity") is not None:
        parts.append(f"sensitivity {pct(p['sensitivity'])}")
    if p.get("auc") is not None:
        parts.append(f"AUC {auc(p['auc'])}")
    return "; ".join(parts)


def short_result(p):
    if p.get("balanced_accuracy") is not None:
        return f"BA {pct(p['balanced_accuracy'])}"
    if p.get("accuracy") is not None:
        return f"Acc. {pct(p['accuracy'])}"
    if p.get("auc") is not None:
        return f"AUC {auc(p['auc'])}"
    return ""


def jsonld(obj):
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{text}</script>'


def clip(text, n=300):
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= n else text[: n - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"


class Site:
    """What every page needs to know."""

    def __init__(self, site, typed, version, last_updated, stats):
        self.site = site
        self.title = site["title"]
        self.tagline = site.get("tagline", "")
        self.base = (site.get("site_url") or "").rstrip("/") + "/" if site.get("site_url") else ""
        self.repo = site.get("repository_url") or ""
        self.version = version
        self.updated = last_updated
        self.stats = stats
        self.papers = sorted(typed["papers"], key=lambda p: (-p["year"], p["id"]))
        self.datasets = typed["datasets"]
        self.regs = typed["registered_studies"]
        self.efforts = typed["ongoing_efforts"]
        self.aggs = typed["aggregators"]
        self.reviews = typed["reviews"]
        self.by_id = {p["id"]: p for p in self.papers}
        self.pages = []  # (path, lastmod) for the sitemap

    def full_title(self, title, limit=70):
        whole = f"{title} | {self.title}"
        return whole if len(whole) <= limit else title

    def abs(self, path):
        return self.base + ("" if path == "index.html" else path) if self.base else ""

    def counts(self):
        t = self.stats["totals"]
        return {"papers": t["papers"], "registered": t["registered_studies"], "efforts": t["ongoing_efforts"],
                "datasets": t["datasets"], "aggregators": t["aggregators"], "reviews": t["reviews"]}

    # -- shared page parts --
    def head(self, path, title, desc, data=(), og_type="website"):
        root = "../" * path.count("/")
        url = self.abs(path)
        out = [f"<title>{h(title)}</title>", f'<meta name="description" content="{h(desc)}">']
        if url:
            out.append(f'<link rel="canonical" href="{h(url)}">')
        out += [f'<meta property="og:type" content="{og_type}">',
                f'<meta property="og:site_name" content="{h(self.title)}">',
                f'<meta property="og:title" content="{h(title)}">',
                f'<meta property="og:description" content="{h(desc)}">']
        if url:
            out += [f'<meta property="og:url" content="{h(url)}">',
                    f'<meta property="og:image" content="{h(self.base)}assets/social-card.png">',
                    '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
                    f'<meta property="og:image:alt" content="{h(self.title)}: {h(self.tagline)}">']
        if path == "index.html" and self.site.get("google_verification"):
            out.append(f'<meta name="google-site-verification" content="{h(self.site["google_verification"])}">')
        out += ['<meta name="twitter:card" content="summary_large_image">',
                f'<link rel="icon" href="{root}assets/favicon.svg" type="image/svg+xml">',
                f'<link rel="stylesheet" href="{root}assets/style.css">',
                '<script>document.documentElement.classList.add("js")</script>']
        out += [jsonld(d) for d in data if d]
        return "\n  ".join(out)

    def header(self, root, active):
        def item(href, label, key):
            # on the section's own page the link is the current page; on pages inside the section it marks the section
            current = "" if key != active else f' aria-current="{"page" if root == "" else "true"}"'
            return f'<li><a href="{root}{href}"{current}>{label}</a></li>'
        items = "\n          ".join(item(*n) for n in NAV)
        return (f'<header class="site-head">\n    <div class="wrap">\n'
                f'      <a class="brand" href="{root}index.html" aria-label="{h(self.title)}, home">\n        {LOGO}\n'
                f'        <span>{h(self.title)}</span>\n      </a>\n'
                f'      <a class="updated" href="{root}methods.html#history" title="What changed in each update">'
                f'Last updated <time datetime="{h(self.updated)}">{fmt_date(self.updated)}</time></a>\n'
                f'      <nav class="site-nav" aria-label="Main">\n        <ul>\n          {items}\n        </ul>\n      </nav>\n'
                f'    </div>\n  </header>')

    def footer(self, root):
        s = self.site
        repo = (f' Source, update protocol and issue tracker on <a href="{h(self.repo)}">GitHub</a>.' if self.repo else "")
        return (f'<p>{h(self.title)}. Version {self.version}, last updated {fmt_date(self.updated)}.</p>'
                f'<p>Data licensed <a href="{h(s.get("license_data_url", "https://creativecommons.org/licenses/by/4.0/"))}">'
                f'{h(s.get("license_data", "CC BY 4.0"))}</a>; website code {h(s.get("license_code", "MIT"))}.{repo}</p>'
                f'<p>{self.ai_notice(root, short=True)}</p>'
                f'<p>Performance figures are as reported by each study\'s authors and are not comparable across studies. '
                f'Check the original papers before relying on them, and cite them when you use them. Linked papers and '
                f'datasets belong to their authors; see <a href="{root}methods.html#licence">Licence and credit</a>.</p>')

    def report_links(self, root):
        """How to report an error: the GitHub error form and/or an email to the maintainer."""
        out = []
        if self.repo:
            out.append(f'<a href="{h(self.repo)}/issues/new?template=report-error.yml">report it on GitHub</a>')
        contact = self.site.get("contact", "")
        if contact:
            subject = "Spectroscopic%20Liquid%20Biopsy%20Atlas%3A%20error%20report"
            out.append(f'email <a href="mailto:{h(contact)}?subject={subject}">{h(contact)}</a>')
        if not out:
            out.append(f'<a href="{root}methods.html#contribute">tell the maintainers</a>')
        return " or ".join(out)

    def ai_notice(self, root, short=False):
        """The disclaimer that the records were gathered with AI tools, with a way to report errors."""
        if short:
            return ("The records were gathered and extracted with the help of AI tools and may contain errors. "
                    f"If you find one, please {self.report_links(root)}.")
        return ("<strong>How these records were made.</strong> The studies were found and their details extracted with the "
                "help of AI tools, then checked, so some data may not be accurate. Check the original paper before relying "
                f"on any value, and if you find an error, please {self.report_links(root)}.")

    def page(self, path, title, desc, body, active="studies", data=(), lastmod=None, og_type="website"):
        root = "../" * path.count("/")
        html = (f'<!doctype html>\n<html lang="en">\n<head>\n  <meta charset="utf-8">\n'
                f'  <meta name="viewport" content="width=device-width, initial-scale=1">\n'
                f'  {self.head(path, title, desc, data, og_type)}\n</head>\n<body>\n'
                f'  <a class="skip" href="#main">Skip to content</a>\n  {self.header(root, active)}\n\n'
                f'  <main id="main" class="wrap">\n{body}\n  </main>\n\n'
                f'  <footer class="site-foot"><div class="wrap">{self.footer(root)}</div></footer>\n</body>\n</html>\n')
        out = DOCS / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
        self.pages.append((path, lastmod or self.updated))

    def website_ld(self):
        return {"@type": "WebSite", "name": self.title, "url": self.base} if self.base else None

    def breadcrumb_ld(self, trail):
        """trail: [(name, path or None)]"""
        if not self.base:
            return None
        return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            dict({"@type": "ListItem", "position": i + 1, "name": name}, **({"item": self.abs(p)} if p else {}))
            for i, (name, p) in enumerate(trail)]}


def crumbs(trail, root):
    items = []
    for name, path in trail:
        items.append(f'<li><a href="{root}{path}">{h(name)}</a></li>' if path else f'<li aria-current="page">{h(name)}</li>')
    return f'    <nav class="crumbs" aria-label="Breadcrumb"><ol>{"".join(items)}</ol></nav>'


def dl(rows):
    out = []
    for label, value, *opt in rows:
        if value in (None, "", "NR"):
            continue
        cls = ' class="full"' if opt and opt[0] else ""
        out.append(f'<div{cls}><dt>{h(label)}</dt><dd>{value}</dd></div>')
    return '<dl class="detail">' + "".join(out) + "</dl>"


def link(url, text=None):
    if not url or not re.match(r"^https?://", str(url)):
        return h(text or url or "")
    return f'<a href="{h(url)}" rel="noopener">{h(text or url)}</a>'


# ---- topics ---------------------------------------------------------------------------------------------
class Topic:
    def __init__(self, kind, slug, label, phrase, papers, filt=None, note=None, about=None):
        self.kind, self.slug, self.label, self.phrase = kind, slug, label, phrase
        self.papers, self.filt, self.note, self.about = papers, filt, note, about
        self.path = f"browse/{slug}.html"
        self.ids = {p["id"] for p in papers}


def make_topics(S):
    papers = S.papers
    topics = {"biofluid": [], "disease": [], "condition": [], "technique": []}
    covered = set()
    for slug, label, phrase, values, filt in BIOFLUIDS:
        if values is None:
            sel = [p for p in papers if any(t not in covered for t in split_multi(p.get("biofluid")) if t != "NR")]
        else:
            covered.update(values)
            sel = [p for p in papers if set(split_multi(p.get("biofluid"))) & set(values)]
        if sel:
            topics["biofluid"].append(Topic("biofluid", slug, label, phrase, sel, filt))
    for value, spec in DISEASES.items():
        if not spec:
            continue
        sel = [p for p in papers if p.get("disease_category") == value]
        if len(sel) >= MIN_DISEASE:
            slug, label, phrase = spec
            topics["disease"].append(Topic("disease", slug, label, f"Raman or infrared spectroscopy of human biofluids for {phrase}",
                                           sel, "disease=" + quote(value), about=label))
    topics["disease"].sort(key=lambda t: -len(t.papers))
    for slug, label, phrase, pattern in CONDITIONS:
        rx = re.compile(pattern, re.I)
        sel = [p for p in papers if rx.search(f"{p.get('title', '')} || {p.get('condition', '')}")]
        if len(sel) >= MIN_TOPIC:
            t = Topic("condition", slug, label, f"Raman or infrared spectroscopy of human biofluids for {phrase}", sel,
                      note=("Studies are grouped here by keywords in their title and condition, so the list can include studies "
                            f"in which {phrase} is one of several conditions or a comparison group."), about=label)
            t.rx = rx
            topics["condition"].append(t)
    topics["condition"].sort(key=lambda t: -len(t.papers))
    for slug, label, phrase, test, filt in TECHNIQUES:
        sel = [p for p in papers if test(p)]
        if len(sel) >= MIN_TOPIC:
            topics["technique"].append(Topic("technique", slug, label, f"{phrase} of human biofluids", sel, filt))
    return topics


KIND_TITLE = {"biofluid": "By biofluid", "disease": "By disease area", "condition": "By condition", "technique": "By technique"}


def topic_title(t):
    if t.kind == "biofluid":
        return f"{t.label}: Raman and infrared spectroscopy for disease diagnosis"
    if t.kind == "technique":
        return f"{t.label} of human biofluids for disease diagnosis"
    return f"{t.label}: diagnosis by Raman and infrared spectroscopy of biofluids"


def topic_head_title(t, limit=70):
    """A shorter version of the topic title for the browser tab and search results."""
    for cand in (f"{t.label}: Raman and infrared spectroscopy" if t.kind != "technique" else f"{t.label} of human biofluids",
                 f"{t.label}: spectroscopy studies"):
        if len(cand) <= limit:
            return cand
    return t.label


def top_counts(values, n=3):
    c = Counter(v for v in values if v and v != "NR" and not v.startswith("Other"))
    return c.most_common(n)


def summary_sentences(t, S):
    ps = t.papers
    n = len(ps)
    years = [p["year"] for p in ps]
    span = f"in {years[0]}" if min(years) == max(years) else f"from {min(years)} to {max(years)}"
    out = [f"The atlas lists {plural(n, 'published study', 'published studies')}, {span}, that used {t.phrase}."]
    detail = []
    fam = Counter(p.get("technique_family") for p in ps)
    sers = sum(1 for p in ps if "SERS" in split_multi(p.get("technique")))
    if t.kind != "technique":
        bits = []
        if fam["Raman"]:
            bits.append(f"{fam['Raman']} used Raman methods" + (f" ({sers} of them surface-enhanced)" if sers else ""))
        if fam["IR"]:
            bits.append(f"{fam['IR']} infrared methods")
        if fam["Raman+IR"]:
            bits.append(f"{fam['Raman+IR']} both")
        if bits:
            detail.append((", ".join(bits[:-1]) + " and " + bits[-1] if len(bits) > 1 else bits[0]) + ".")
    if t.kind in ("biofluid", "technique"):
        top = top_counts([DISEASES.get(p.get("disease_category")) and DISEASES[p["disease_category"]][2] for p in ps])
        if top:
            detail.append("The disease areas studied most are " + _join([f"{k} ({v})" for k, v in top]) + ".")
    else:
        fluids = [f for p in ps for f in split_multi(p.get("biofluid"))]
        top = top_counts([f.lower() if f not in ("CSF",) else "cerebrospinal fluid" for f in fluids])
        if top:
            detail.append("The samples used most are " + _join([f"{k} ({v})" for k, v in top]) + ".")
    sizes = [p["n_participants"] for p in ps if p.get("n_participants")]
    if sizes:
        med = statistics.median(sizes)
        med = int(med) if float(med).is_integer() else round(med, 1)
        detail.append(f"Of the {plural(len(sizes), 'study', 'studies')} that report how many people took part, the median is {med:,} "
                      f"participants (range {min(sizes):,} to {max(sizes):,}).")
    ext = sum(1 for p in ps if p.get("validation_type") == "External cohort")
    opn = sum(1 for p in ps if p.get("data_availability") == "Open")
    detail.append(f"{_cap(_count_phrase(ext, 'tested its model', 'tested their models'))} on an external cohort, and "
                  f"{_count_phrase(opn, 'made its data', 'made their data')} openly available.")
    return out[0], " ".join(detail)


def _count_phrase(n, one, many):
    """'no study tested its model', '1 study tested its model', '5 studies tested their models'"""
    if n == 0:
        return f"no study {one}"
    return f"{plural(n, 'study', 'studies')} {one if n == 1 else many}"


def _cap(s):
    return s[:1].upper() + s[1:]


def _join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def study_table(ps, root, caption=None):
    rows = []
    for p in ps:
        method = h(p.get("technique", ""))
        rows.append(
            f'<tr><td><a class="who" href="{root}study/{p["id"]}.html">{h(p["first_author"])} {p["year"]}</a>'
            f'<span class="id">{p["id"]}</span></td>'
            f'<td class="title-cell">{h(p["title"])}</td><td class="wide">{h(p.get("condition", ""))}</td>'
            f'<td>{h(p.get("biofluid", ""))}<span class="sub">{method}</span></td>'
            f'<td class="num">{num(p.get("n_participants"))}</td><td class="num">{num(p.get("n_samples"))}</td>'
            f'<td>{h(p.get("validation_type", ""))}</td>'
            f'<td class="num">{short_result(p)}</td></tr>')
    cap = f"<caption class=\"visually-hidden\">{h(caption)}</caption>" if caption else ""
    return ('<div class="table-wrap"><table class="data static">' + cap +
            '<thead><tr><th>Study</th><th>Title</th><th>Condition</th><th>Sample and method</th>'
            '<th class="num">Participants</th><th class="num">Samples</th><th>Validation</th><th class="num">Result</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table></div>")


RESULT_NOTE = ("Result: balanced accuracy (BA, the mean of sensitivity and specificity), otherwise accuracy or AUC, "
               "as reported by the authors for their most independent evaluation. Results are not comparable across studies.")


def topic_datasets(t, S):
    out = []
    for d in S.datasets:
        if d.get("category") not in DATA_CATS:
            continue
        hit = d.get("paper_id") in t.ids
        if not hit and t.kind == "condition":
            hit = bool(t.rx.search(f"{d.get('name', '')} {d.get('clinical_target_or_labels', '')}"))
        if not hit and t.kind == "biofluid":
            words = {"serum": r"serum", "plasma": r"plasma", "whole-blood": r"whole blood|blood cell|red cell|dried blood|\bblood\b",
                     "saliva": r"saliva", "urine": r"urine|urinary", "extracellular-vesicles": r"vesicle|exosome",
                     "respiratory-samples": r"swab|sputum|lavage|nasal|pharyn", "cerebrospinal-fluid": r"cerebrospinal|\bcsf\b"}
            if t.slug in words:
                hit = bool(re.search(words[t.slug], d.get("sample_type", ""), re.I))
        if hit:
            out.append(d)
    return out


def topic_regs(t, S):
    out = []
    for r in S.regs:
        if t.kind == "disease":
            hit = r.get("disease_category") and DISEASES.get(r["disease_category"]) and DISEASES[r["disease_category"]][0] == t.slug
        elif t.kind == "condition":
            hit = bool(t.rx.search(f"{r.get('title', '')} {r.get('condition', '')}"))
        elif t.kind == "biofluid":
            vals = next((v for s, _, _, v, _ in BIOFLUIDS if s == t.slug), None)
            hit = bool(vals and set(split_multi(r.get("biofluid"))) & set(vals))
        else:
            hit = bool(set(split_multi(r.get("db_paper_ids"))) & t.ids)
        if hit:
            out.append(r)
    return out


def write_topic(t, S, all_topics):
    root = "../"
    title = topic_title(t)
    first, rest = summary_sentences(t, S)
    desc = clip(f"{len(t.papers)} published studies of {t.phrase}, with sample type, technique, study size, validation "
                f"and reported accuracy.", 158)
    filt = (f'<p class="small"><a href="../studies.html?{t.filt}">Filter, chart and download these studies in the interactive table</a>.</p>'
            if t.filt else "")
    ds = topic_datasets(t, S)
    regs = topic_regs(t, S)
    sections = []
    if ds:
        items = "".join(f'<li>{link(d.get("url"), d["name"])}<span class="muted"> {h(d.get("host", ""))}'
                        f'{", licence " + h(d["license"]) if given(d.get("license")) else ""}</span></li>' for d in ds)
        sections.append(f'    <section class="section" aria-labelledby="h-ds"><h2 id="h-ds">Open datasets</h2>'
                        f'<p class="muted">Spectra held by their authors. Check each licence before reuse.</p><ul class="plain">{items}</ul></section>')
    if regs:
        items = "".join(f'<li>{link(r.get("url"), r["registry_id"])}: {h(r.get("acronym") + ": " if r.get("acronym") else "")}'
                        f'{h(r["title"])} <span class="muted">({h(r.get("status_group", ""))})</span></li>' for r in regs)
        sections.append(f'    <section class="section" aria-labelledby="h-reg"><h2 id="h-reg">Registered clinical studies</h2>'
                        f'<ul class="plain">{items}</ul></section>')
    others = [o for o in all_topics if o.kind == t.kind and o.slug != t.slug]
    see = "".join(f'<li><a href="{o.slug}.html">{h(o.label)}</a> <span class="n">{len(o.papers)}</span></li>' for o in others)
    note = f'<p class="small muted" style="margin-top:0.5rem">{h(t.note)}</p>' if t.note else ""
    body = (crumbs([("Published studies", "studies.html"), ("Browse by topic", "browse/index.html"), (t.label, None)], root) + "\n"
            f'    <div class="page-head topic-head">\n      <h1>{h(title)}</h1>\n      <p>{h(first)}</p>\n    </div>\n'
            f'    <div class="prose"><p>{h(rest)}</p>{note}{filt}</div>\n'
            f'    <section class="section" aria-labelledby="h-studies"><h2 id="h-studies">Studies</h2>'
            f'<p class="small muted">{h(RESULT_NOTE)}</p>\n    {study_table(t.papers, root, title)}</section>\n'
            + "\n".join(sections) +
            f'\n    <section class="section" aria-labelledby="h-more"><h2 id="h-more">More topics {KIND_TITLE[t.kind].lower()}</h2>'
            f'<ul class="topic-list cols">{see}</ul><p class="small" style="margin-top:0.75rem"><a href="index.html">All topics</a></p></section>')
    data = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc,
             "url": S.abs(t.path) or None, "isPartOf": S.website_ld(), "dateModified": S.updated,
             "about": {"@type": "MedicalCondition", "name": t.about} if t.about else None,
             "numberOfItems": len(t.papers)},
            S.breadcrumb_ld([("Published studies", "studies.html"), ("Browse by topic", "browse/index.html"), (t.label, t.path)])]
    data[0] = {k: v for k, v in data[0].items() if v is not None}
    S.page(t.path, S.full_title(topic_head_title(t)), desc, body, data=data, og_type="website")


def write_browse_index(topics, S):
    root = "../"
    groups = []
    for kind, ts in topics.items():
        items = "".join(f'<li><a href="{t.slug}.html">{h(t.label)}</a> <span class="n">{len(t.papers)}</span></li>' for t in ts)
        groups.append(f'<section aria-labelledby="h-{kind}"><h2 id="h-{kind}">{KIND_TITLE[kind]}</h2><ul class="topic-list">{items}</ul></section>')
    title = "Browse studies by biofluid, disease and technique"
    desc = ("Raman and infrared spectroscopy studies of human biofluids by sample (serum, saliva, urine and others), disease "
            "and technique (SERS, ATR-FTIR, NIR).")
    body = (crumbs([("Published studies", "studies.html"), ("Browse by topic", None)], root) + "\n"
            f'    <div class="page-head topic-head">\n      <h1>{title}</h1>\n'
            f'      <p>Each topic page summarises the published studies on one biofluid, disease or technique and lists them, '
            f'with links to the papers, to open data and to registered clinical studies. A study can appear under several topics.</p>\n    </div>\n'
            f'    <div class="topic-grid">{"".join(groups)}</div>\n'
            f'    <p class="small" style="margin-top:1.5rem">To combine filters, chart the results or download them, use the '
            f'<a href="../studies.html">interactive table of all {len(S.papers)} studies</a>.</p>')
    data = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc,
             "url": S.abs("browse/index.html") or None, "isPartOf": S.website_ld()},
            S.breadcrumb_ld([("Published studies", "studies.html"), ("Browse by topic", "browse/index.html")])]
    data[0] = {k: v for k, v in data[0].items() if v is not None}
    S.page("browse/index.html", S.full_title(title), desc, body, data=data)


# ---- study pages ----------------------------------------------------------------------------------------
def write_study(p, S, membership, ds_by_id):
    root = "../"
    pid = p["id"]
    path = f"study/{pid}.html"
    dz = DISEASES.get(p.get("disease_category"))
    disease_topic = next((t for t in membership.get(pid, []) if t.kind == "disease"), None)
    trail = [("Published studies", "studies.html")]
    if disease_topic:
        trail.append((disease_topic.label, disease_topic.path))
    trail.append((pid, None))
    doi_url = f"https://doi.org/{p['doi']}" if p.get("doi") else (p.get("url") or "")
    byline = f'First author {h(p["first_author"])}, <cite>{h(p.get("journal", ""))}</cite>, {p["year"]}.'
    if p.get("doi"):
        byline += f' <a href="{h(doi_url)}" rel="noopener">doi:{h(p["doi"])}</a>'
    fluid = h(p.get("biofluid", "")) + (f": {h(p['biofluid_detail'])}" if given(p.get("biofluid_detail")) else "")
    count = lambda k: num(p.get(k)) or "Not reported"  # noqa: E731
    counted = ". ".join(x for x in [p.get("counts_basis"), p.get("counts_note")] if given(x))
    glance = dl([
        ("Condition", h(p.get("condition"))),
        ("Disease area", f'<a href="{root}{disease_topic.path}">{h(disease_topic.label)}</a>' if disease_topic else (h(dz[1]) if dz else h(p.get("disease_category")))),
        ("Biofluid", fluid),
        ("Technique", h(p.get("technique"))),
        ("Participants", count("n_participants")),
        ("Samples", count("n_samples")),
        ("Spectra", count("n_spectra")),
        ("Groups", h(p.get("cohort")), True),
        ("How these were counted", h(counted), True),
        ("Country", h(p.get("country"))),
        ("Validation", h(p.get("validation_type"))),
        ("Headline result", h(headline(p))),
        ("Data availability", h(p.get("data_availability"))),
    ])
    prep = " ".join(x for x in [f"{p['sample_state']}." if given(p.get("sample_state")) else "", p.get("sample_prep_conditions") or ""] if x)
    methods = dl([
        ("Instrument", h(p.get("instrument"))),
        ("Excitation or spectral range", h(p.get("excitation_or_range"))),
        ("Sample preparation", h(prep)),
        ("Preprocessing", h(p.get("preprocessing"))),
        ("Classifier", h(p.get("classifier"))),
        ("Validation", h(": ".join(x for x in [p.get("validation_type"), p.get("validation_detail")] if given(x)))),
        ("Performance reported per", h(p.get("classification_level"))),
        ("Results", h(p.get("performance_summary")), True),
        ("Notes", h(p.get("notes")), True),
    ])
    links = []
    if doi_url:
        links.append(f'<li>Paper: {link(doi_url, p.get("doi") or "publisher page")}</li>')
    if p.get("oa_url"):
        links.append(f'<li>Free full text: {link(p["oa_url"])}</li>')
    if p.get("data_url"):
        links.append(f'<li>Data: {link(p["data_url"])}</li>')
    if p.get("code_url"):
        links.append(f'<li>Code: {link(p["code_url"])}</li>')
    for did in split_multi(p.get("linked_datasets")):
        d = ds_by_id.get(did)
        if d:
            links.append(f'<li>Dataset: {link(d.get("url"), d["name"])}</li>')
    for r in p.get("registrations", []):
        links.append(f'<li>Registered study: <a href="{root}ongoing.html?id={h(r["id"])}">{h(r["registry_id"])}</a></li>')
    for e in p.get("efforts", []):
        links.append(f'<li>Related effort: <a href="{root}ongoing.html?id={h(e["id"])}">{h(e["name"])}</a></li>')
    mine = membership.get(pid, [])
    tags = "".join(f'<a href="{root}{t.path}">{h(t.label)}</a>' for t in mine)
    # related: same condition topic, else same disease area and biofluid group; newest first
    pool = []
    for t in [t for t in mine if t.kind == "condition"] + [t for t in mine if t.kind == "disease"]:
        pool += [q for q in t.papers if q["id"] != pid and q not in pool]
        if len(pool) >= 6:
            break
    related = "".join(
        f'<li><a href="{q["id"]}.html">{h(q["title"])}</a><span class="muted"> {h(q["first_author"])} {q["year"]}; '
        f'{h(q.get("biofluid", ""))}; {h(q.get("technique", ""))}</span></li>' for q in pool[:6])
    basis = {"Full text": "the full text", "Abstract only": "the abstract only"}.get(p.get("extraction_basis"), p.get("extraction_basis") or "")
    record_url = S.abs(path) or path
    cite_paper = f'{h(p["first_author"])} ({p["year"]}). {h(p["title"])}. <i>{h(p.get("journal", ""))}</i>.' + (f" {h(doi_url)}" if doi_url else "")
    who = ", ".join(S.site.get("maintainers", []))
    cite_record = (f'{h(who)}. ' if who else "") + f'{h(S.title)}, version {S.version}, record {pid}. {h(record_url)}'
    report = S.report_links(root)
    body = (crumbs(trail, root) + "\n"
            f'    <article class="record">\n'
            f'    <div class="page-head record-head">\n      <h1>{h(p["title"])}</h1>\n      <p class="byline">{byline}</p>\n'
            + (f'      <p class="lead">{h(p["summary"])}</p>\n' if given(p.get("summary")) else "") +
            f'    </div>\n'
            f'    <section class="sheet record-card" aria-labelledby="h-glance"><h2 id="h-glance">Study at a glance</h2>{glance}</section>\n'
            f'    <section class="section" aria-labelledby="h-methods"><h2 id="h-methods">Methods and results as reported</h2>{methods}</section>\n'
            + (f'    <section class="section" aria-labelledby="h-links"><h2 id="h-links">Links</h2><ul class="plain">{"".join(links)}</ul></section>\n' if links else "")
            + (f'    <section class="section" aria-labelledby="h-topics"><h2 id="h-topics">Topics</h2><p class="topic-tags">{tags}</p></section>\n' if tags else "")
            + (f'    <section class="section" aria-labelledby="h-related"><h2 id="h-related">Related studies</h2><ul class="plain related">{related}</ul></section>\n' if related else "")
            + f'    <section class="section" aria-labelledby="h-record"><h2 id="h-record">About this record</h2><div class="prose">'
            f'<p>Extracted from {h(basis)} with the help of AI tools' + (f'; added {fmt_date(p["added"])}' if p.get("added") else "") + '. '
            f'Figures are as reported by the authors, and the extraction may contain errors: check the paper before relying on them. '
            f'If something is wrong, please {report}. '
            f'<a href="{root}studies.html?id={pid}">Open this study in the interactive table</a>.</p>'
            f'<h3>How to cite</h3><p class="cite">Cite the original paper: {cite_paper}<br>If you use this record: {cite_record}</p>'
            f'</div></section>\n    </article>')
    fluids = "; ".join(t if t.isupper() else t[:1].lower() + t[1:] for t in split_multi(p.get("biofluid")))
    desc_bits = [f"{p.get('technique', '')} of {fluids} for {p.get('condition', '')}"]
    if p.get("n_participants"):
        desc_bits.append(f"{p['n_participants']:,} participants")
    if headline(p):
        desc_bits.append(headline(p))
    desc = clip(f"{p['first_author']} {p['year']}: " + "; ".join(desc_bits) + ".", 158)
    article = {"@type": "ScholarlyArticle", "name": p["title"], "author": {"@type": "Person", "name": p["first_author"]},
               "datePublished": str(p["year"])}
    if p.get("journal"):
        article["isPartOf"] = {"@type": "Periodical", "name": p["journal"]}
    if doi_url:
        article["sameAs"] = doi_url
    if p.get("doi"):
        article["identifier"] = {"@type": "PropertyValue", "propertyID": "DOI", "value": p["doi"]}
    if given(p.get("condition")):
        article["about"] = {"@type": "MedicalCondition", "name": p["condition"]}
    page = {"@context": "https://schema.org", "@type": "WebPage", "name": p["title"], "description": desc,
            "inLanguage": "en", "about": article}
    if S.base:
        page.update({"url": S.abs(path), "isPartOf": S.website_ld()})
    if p.get("added"):
        page["dateModified"] = p["added"]
    who = f" ({p['first_author']} {p['year']})"
    S.page(path, clip(p["title"], max(40, 72 - len(who))) + who, desc, body,
           data=[page, S.breadcrumb_ld([(n, x) if x else (n, path) for n, x in trail])], lastmod=p.get("added"), og_type="article")


# ---- generated blocks in the hand-written pages ---------------------------------------------------------
def fill(text, name, content):
    pattern = re.compile(rf"(<!-- gen:{re.escape(name)} -->)(.*?)(<!-- /gen:{re.escape(name)} -->)", re.S)
    if not pattern.search(text):
        raise SystemExit(f"Generated block '{name}' not found; restore the <!-- gen:{name} --> markers.")
    return pattern.sub(lambda m: m.group(1) + content + m.group(3), text, count=1)


def static_block(inner):
    return f'<div data-static>{inner}</div>'


def dataset_ld(S):
    s, st = S.site, S.stats
    keywords = ["Raman spectroscopy", "surface-enhanced Raman spectroscopy", "SERS", "infrared spectroscopy", "FTIR", "ATR-FTIR",
                "near-infrared spectroscopy", "vibrational spectroscopy", "liquid biopsy", "biofluids", "serum", "plasma", "saliva",
                "urine", "disease diagnosis", "diagnostic accuracy", "machine learning", "spectral datasets"]
    base = S.base
    dl_url = (lambda f: f"{base}downloads/{f}") if base else (lambda f: f"downloads/{f}")
    XLSX_NAME, ZIP_NAME = S.xlsx, S.zip
    creator = ([{"@type": "Person", "name": m} for m in s.get("maintainers", [])]
               or [{"@type": "Organization", "name": f"{S.title} contributors"}])
    t = st["totals"]
    desc = (f"{s.get('description', '')} Version {S.version} holds {t['papers']} published studies "
            f"({st['papers']['years'][0]}-{st['papers']['years'][1]}) with technique, biofluid, instrument, numbers of participants, samples and spectra, validation "
            f"design and reported sensitivity, specificity and AUC; {t['registered_studies']} registered clinical studies; "
            f"{t['ongoing_efforts']} companies, projects and networks; {t['datasets']} linked spectral datasets and libraries; "
            f"{t['aggregators']} meta-analyses and compilations; and {t['reviews']} reviews. Datasets are linked where their "
            f"authors hold them, not copied.")
    d = {"@context": "https://schema.org", "@type": "Dataset", "name": S.title, "description": desc,
         "version": S.version, "dateModified": S.updated, "datePublished": s.get("first_release"),
         "license": s.get("license_data_url", "https://creativecommons.org/licenses/by/4.0/"),
         "isAccessibleForFree": True, "creator": creator, "keywords": keywords, "inLanguage": "en",
         "temporalCoverage": f"{st['papers']['years'][0]}/{st['papers']['years'][1]}",
         "measurementTechnique": ["Raman spectroscopy", "Surface-enhanced Raman spectroscopy", "Fourier-transform infrared spectroscopy",
                                  "Attenuated total reflection infrared spectroscopy", "Near-infrared spectroscopy"],
         "variableMeasured": ["Disease or condition", "Biofluid", "Spectroscopic technique", "Instrument", "Number of participants", "Number of samples", "Number of spectra",
                              "Validation design", "Sensitivity", "Specificity", "Accuracy", "Area under the ROC curve", "Data availability"],
         "distribution": [
             {"@type": "DataDownload", "name": "All tables as an Excel workbook", "encodingFormat":
              "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "contentUrl": dl_url(XLSX_NAME)},
             {"@type": "DataDownload", "name": "All tables as CSV files (ZIP)", "encodingFormat": "application/zip", "contentUrl": dl_url(ZIP_NAME)},
             {"@type": "DataDownload", "name": "All tables as JSON", "encodingFormat": "application/json", "contentUrl": dl_url("database.json")},
             {"@type": "DataDownload", "name": "Published studies (CSV)", "encodingFormat": "text/csv", "contentUrl": dl_url("papers.csv")},
         ]}
    if base:
        d["url"] = base
    if S.repo:
        d["sameAs"] = [S.repo]
    if s.get("doi"):
        d["identifier"] = f"https://doi.org/{s['doi']}"
        d.setdefault("sameAs", []).append(f"https://doi.org/{s['doi']}")
    return {k: v for k, v in d.items() if v not in (None, "", [])}


def files_list(S, everything):
    XLSX_NAME, ZIP_NAME = S.xlsx, S.zip
    sizes = {f.name: f.stat().st_size for f in (DOCS / "downloads").iterdir()}
    def size(f):
        b = sizes.get(f, 0)
        return f"{b / 1e6:.1f} MB" if b > 1e6 else f"{max(1, round(b / 1e3))} KB"
    rows = [(XLSX_NAME, "Excel workbook", "All tables in one workbook, with a summary sheet and the controlled vocabularies."),
            (ZIP_NAME, "CSV files (ZIP)", "One CSV per table, the vocabularies and the data dictionary."),
            ("database.json", "JSON", "All tables in one file, for programmatic use.")]
    if everything:
        for f in ("papers.csv", "registered_studies.csv", "ongoing_efforts.csv", "aggregating_resources.csv", "datasets.csv",
                  "reviews.csv", "leads.csv", "excluded.csv"):
            if f in sizes:
                rows.append((f, f, ""))
    return "".join(f'<li><a href="downloads/{f}" download>{h(label)}</a><span class="size">{size(f)}</span>'
                   + (f'<span class="what">{h(what)}</span>' if what else "") + "</li>" for f, label, what in rows)


def cite_text(S):
    who = ", ".join(S.site.get("maintainers", []))
    where = S.base or S.repo or ""
    return (f"{who + '. ' if who else ''}{S.title}, version {S.version} (updated {fmt_date(S.updated)}). "
            f"{where + '. ' if where else ''}"
            f"{'https://doi.org/' + S.site['doi'] + '. ' if S.site.get('doi') else ''}"
            f"Data licensed {S.site.get('license_data', 'CC BY 4.0')}.")


def changelog_html(entries):
    return "".join(f'<div><h3>{fmt_date(e["date"])}{" (" + h(e["title"]) + ")" if e.get("title") else ""}</h3>'
                   f'<ul>{"".join("<li>" + h(i) + "</li>" for i in e["items"])}</ul></div>' for e in entries)


def topic_columns(topics, limit=None, root=""):
    cols = []
    for kind, ts in topics.items():
        shown = ts if not limit else ts[:limit.get(kind, len(ts))]
        items = "".join(f'<li><a href="{root}browse/{t.slug}.html">{h(t.label)}</a> <span class="n">{len(t.papers)}</span></li>' for t in shown)
        cols.append(f'<section aria-labelledby="h-t-{kind}"><h3 id="h-t-{kind}">{KIND_TITLE[kind]}</h3><ul class="topic-list">{items}</ul></section>')
    return '<div class="topic-grid">' + "".join(cols) + "</div>"


def refresh_hand_pages(S, topics, changelog):
    c = S.counts()
    st = S.stats
    for name, cfg in PAGES.items():
        path = DOCS / name
        text = path.read_text(encoding="utf-8")
        if name == "index.html":
            title = f"{S.title} | Raman and infrared spectroscopy of biofluids"
            desc = (f"{c['papers']} published studies of Raman, SERS and infrared spectroscopy of human biofluids for disease "
                    f"diagnosis, with registered clinical studies and open datasets.")
            data = [dict({"@context": "https://schema.org"}, **S.website_ld()) if S.base else None, dataset_ld(S)]
        else:
            title = S.full_title(cfg["title"])
            desc = cfg["description"].format(**c)
            # the download and study-list pages also describe the atlas as a dataset, for Google Dataset Search
            data = [dataset_ld(S)] if name in ("studies.html", "resources.html") else []
        text = fill(text, "head", "\n  " + S.head(name, title, desc, data) + "\n  ")
        text = fill(text, "header", "\n  " + S.header("", cfg["nav"]) + "\n  ")
        text = fill(text, "footer", S.footer(""))
        if name in ("index.html", "studies.html"):
            text = fill(text, "ai-notice", "<p>" + S.ai_notice("") + "</p>")
        if name == "methods.html":
            text = fill(text, "contribute", "To suggest a study, a registration, a dataset or a correction, "
                        + S.report_links("").replace("report it on GitHub", "open an issue on GitHub")
                        + ", with the DOI or registry ID and a sentence on why it belongs here.")
            text = fill(text, "contribute-short", S.report_links("").replace("report it on GitHub", "open an issue on GitHub"))
        if name == "index.html":
            text = fill(text, "lead", f"{c['papers']} published studies ({st['papers']['years'][0]}–{st['papers']['years'][1]}), "
                                      f"{c['registered']} registered clinical studies and {c['efforts']} other efforts. "
                                      f"Updated monthly; last updated {fmt_date(S.updated)}.")
            text = fill(text, "count-papers", f"{c['papers']} published studies")
            text = fill(text, "count-registered", f"{c['registered']} registered clinical studies")
            text = fill(text, "count-efforts", f"{c['efforts']} other efforts")
            text = fill(text, "files", files_list(S, False))
            latest = changelog[0] if changelog else None
            text = fill(text, "log", (changelog_html([latest]) + '<p class="small"><a href="methods.html#history">Full update history</a></p>')
                        if latest else '<p class="muted">No updates recorded yet.</p>')
            text = fill(text, "cite", h(cite_text(S)))
            text = fill(text, "topics", topic_columns(topics, {"biofluid": 9, "disease": 8, "condition": 10, "technique": 7}))
        elif name == "studies.html":
            text = fill(text, "count", f"All {c['papers']} studies")
            text = fill(text, "static-papers", static_block(study_table(S.papers, "", "All published studies")))
        elif name == "ongoing.html":
            regs = S.regs
            n = lambda g: sum(1 for r in regs if r.get("status_group") == g)  # noqa: E731
            formal = sum(1 for r in regs if "not a trial registry" not in r.get("registry", ""))
            text = fill(text, "lead", f"{len(regs)} clinical studies using biofluid spectroscopy are on public records ({formal} in trial registries). "
                                      f"{n('Planned or recruiting')} are recruiting or about to start, {n('Completed')} have finished and "
                                      f"{n('Unknown (not updated)')} are past their expected end with no update. Below them are "
                                      f"{len(S.efforts)} other efforts: companies, regulatory decisions, funded projects, networks and cohorts.")
            rows = "".join(f'<tr><td>{link(r.get("url"), r["registry_id"])}<span class="id">{h(r["id"])}</span></td>'
                           f'<td class="title-cell">{h((r["acronym"] + ": ") if r.get("acronym") else "")}{h(r["title"])}</td>'
                           f'<td>{h(r.get("condition", ""))}</td><td>{h(r.get("biofluid", ""))}<span class="sub">{h(r.get("technique", ""))}</span></td>'
                           f'<td>{h(r.get("status_group", ""))}</td><td>{h(r.get("sponsor", ""))}<span class="sub">{h(r.get("country", ""))}</span></td></tr>'
                           for r in sorted(regs, key=lambda r: str(r.get("start_date") or ""), reverse=True))
            text = fill(text, "static-reg", static_block(
                '<div class="table-wrap"><table class="data static"><thead><tr><th>Registry ID</th><th>Title</th><th>Condition</th>'
                f'<th>Sample and method</th><th>Status</th><th>Sponsor and country</th></tr></thead><tbody>{rows}</tbody></table></div>'))
            rows = "".join(f'<tr><td class="title-cell">{link(e.get("url"), e["name"])}<span class="id">{h(e["id"])}</span></td>'
                           f'<td>{h(e.get("effort_type", ""))}</td><td>{h(e.get("organisation", ""))}<span class="sub">{h(e.get("country", ""))}</span></td>'
                           f'<td>{h(e.get("technique", ""))}</td><td>{h(e.get("disease_focus", ""))}</td><td>{h(e.get("stage_or_status", ""))}</td></tr>'
                           for e in S.efforts)
            text = fill(text, "static-eff", static_block(
                '<div class="table-wrap"><table class="data static"><thead><tr><th>Name</th><th>Type</th><th>Organisation and country</th>'
                f'<th>Technique</th><th>Focus</th><th>Stage or status</th></tr></thead><tbody>{rows}</tbody></table></div>'))
        elif name == "resources.html":
            text = fill(text, "files", files_list(S, True))
            data_rows = [d for d in S.datasets if d.get("category") in DATA_CATS]
            lib_rows = [d for d in S.datasets if d.get("category") not in DATA_CATS]
            def ds_table(rows):
                body = "".join(f'<tr><td class="title-cell">{link(d.get("url"), d["name"])}<span class="id">{h(d["id"])}</span></td>'
                               f'<td>{h(d.get("category", ""))}</td><td>{h(d.get("modality", ""))}</td><td class="wide">{h(d.get("sample_type", ""))}</td>'
                               f'<td class="wide">{h(d.get("clinical_target_or_labels", ""))}</td><td>{h(d.get("host", ""))}</td>'
                               f'<td>{h(d.get("license", ""))}</td><td>' + (f'<a href="study/{d["paper_id"]}.html">{d["paper_id"]}</a>' if d.get("paper_id") in S.by_id else "")
                               + "</td></tr>" for d in rows)
                return static_block('<div class="table-wrap"><table class="data static"><thead><tr><th>Dataset</th><th>Kind</th><th>Modality</th>'
                                    '<th>Sample</th><th>Labels</th><th>Host</th><th>Licence</th><th>Study</th></tr></thead>'
                                    f'<tbody>{body}</tbody></table></div>')
            text = fill(text, "static-ds", ds_table(data_rows))
            text = fill(text, "static-lib", ds_table(lib_rows))
            body = "".join(f'<tr><td class="title-cell">{link(a.get("url"), a["name"])}<span class="id">{h(a["id"])}</span></td>'
                           f'<td>{h(a.get("resource_type", ""))}</td><td class="num">{h(a.get("year") or "")}</td>'
                           f'<td class="num">{num(a.get("n_studies_aggregated"))}</td><td class="wide">{h(a.get("pooled_performance", ""))}</td></tr>'
                           for a in S.aggs)
            text = fill(text, "static-syn", static_block(
                '<div class="table-wrap"><table class="data static"><thead><tr><th>Name</th><th>Kind</th><th class="num">Year</th>'
                f'<th class="num">Studies</th><th>Pooled result</th></tr></thead><tbody>{body}</tbody></table></div>'))
            body = "".join(f'<tr><td class="num">{h(r.get("year") or "")}</td><td>{h(r.get("first_author", ""))}</td>'
                           f'<td class="title-cell">{link("https://doi.org/" + r["doi"] if r.get("doi") else r.get("url"), r["title"])}</td>'
                           f'<td>{h(r.get("type", ""))}</td><td class="wide">{h(r.get("journal", ""))}</td></tr>'
                           for r in sorted(S.reviews, key=lambda r: -(r.get("year") or 0)))
            text = fill(text, "static-rev", static_block(
                '<div class="table-wrap"><table class="data static"><thead><tr><th class="num">Year</th><th>First author</th><th>Title</th>'
                f'<th>Kind</th><th>Journal</th></tr></thead><tbody>{body}</tbody></table></div>'))
        elif name == "methods.html":
            text = fill(text, "quality", "".join(f"<li>{h(q)}</li>" for q in S.site.get("quality_notes", [])))
            text = fill(text, "history", changelog_html(changelog))
            text = fill(text, "cite", h(cite_text(S)))
        path.write_text(text, encoding="utf-8")
        S.pages.append((name, S.updated))


# ---- llms.txt ---------------------------------------------------------------------------------------------
def write_llms(S):
    """A plain-text guide for AI assistants and LLM-based search (https://llmstxt.org). Relative links, so it works at any address."""
    c, st = S.counts(), S.stats
    years = st["papers"]["years"]
    text = f"""# {S.title}

> An open, curated atlas of published studies that use vibrational spectroscopy (Raman, SERS, infrared: FTIR, ATR-FTIR, NIR) of human biofluids (serum, plasma, whole blood, saliva, urine, cerebrospinal fluid, sputum, swabs, tears, synovial fluid and others) for disease diagnosis, with registered clinical studies, ongoing efforts, reviews and links to open spectral datasets. Version {S.version}, last updated {S.updated}: {c['papers']} published studies ({years[0]}-{years[1]}), {c['registered']} registered clinical studies, {c['efforts']} other efforts, {c['datasets']} datasets and libraries, {c['aggregators']} meta-analyses and compilations, {c['reviews']} reviews.

Each study record gives the condition compared, biofluid, technique and instrument, the number of participants (distinct people), samples (specimens) and spectra, the validation design (external cohort, independent test set, cross-validation), whether performance was computed per patient or per spectrum, and the headline sensitivity, specificity, accuracy and AUC as published for the most independent evaluation reported. Values are as published, not recalculated. Datasets are linked where their authors hold them; please credit the original studies.

## Main pages

- [Published studies](studies.html): searchable, filterable table of all studies, with charts of reported accuracy against study size
- [Browse by biofluid, disease or technique](browse/index.html): topic pages with a summary and the list of studies
- [Ongoing work](ongoing.html): registered clinical studies, companies, regulatory decisions, funded projects and cohorts
- [Data and resources](resources.html): downloads of the whole atlas, open spectral datasets and libraries, meta-analyses and reviews
- [Methods](methods.html): scope, searches, extraction rules, field definitions, quality checks and change log

## Data

- [Field definitions](data/dictionary.json): every column, its type and meaning
- [Studies as JSON](data/papers.json): one record per published study; each also has its own page, study/P001.html and so on
- [All tables as CSV](downloads/{S.zip}) and [as one Excel workbook](downloads/{S.xlsx})

## Notes for readers and models

- "Participants", "samples" and "spectra" are separate counts; many studies measure several spectra per sample, so spectra counts are not cohort sizes.
- Blank values mean the source read (often the abstract only) does not state them. Where only participants are given, one sample per person is assumed, and the counts_basis field says so.
- Results are not comparable across studies: designs, comparisons and validation differ. Cite the original paper for any figure you use.
- The records were found and extracted with the help of AI tools and then checked, but some values may be inaccurate. Verify any value against the original paper.
"""
    (DOCS / "llms.txt").write_text(text, encoding="utf-8")


# ---- sitemap and robots ---------------------------------------------------------------------------------
def write_sitemap(S):
    sitemap = DOCS / "sitemap.xml"
    robots = ["User-agent: *", "Allow: /"]
    if S.base:
        order = {"index.html": 0}
        pages = sorted(set(S.pages), key=lambda x: (order.get(x[0], 1), x[0]))
        xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        xml += [f"  <url><loc>{h(S.abs(p))}</loc><lastmod>{(m or S.updated)[:10]}</lastmod></url>" for p, m in pages]
        xml.append("</urlset>")
        sitemap.write_text("\n".join(xml) + "\n", encoding="utf-8")
        robots.append(f"Sitemap: {S.base}sitemap.xml")
    elif sitemap.exists():
        sitemap.unlink()
    (DOCS / "robots.txt").write_text("\n".join(robots) + "\n", encoding="utf-8")


def build(site, typed, version, last_updated, stats, changelog, xlsx_name, zip_name):
    S = Site(site, typed, version, last_updated, stats)
    S.xlsx, S.zip = xlsx_name, zip_name
    for folder in ("study", "browse"):
        if (DOCS / folder).exists():
            shutil.rmtree(DOCS / folder)
    topics = make_topics(S)
    flat = [t for ts in topics.values() for t in ts]
    membership = {}
    for t in flat:
        for p in t.papers:
            membership.setdefault(p["id"], []).append(t)
    ds_by_id = {d["id"]: d for d in S.datasets}
    refresh_hand_pages(S, topics, changelog)
    write_browse_index(topics, S)
    for t in flat:
        write_topic(t, S, flat)
    for p in S.papers:
        write_study(p, S, membership, ds_by_id)
    write_sitemap(S)
    write_llms(S)
    return {"study pages": len(S.papers), "topic pages": len(flat), "pages in sitemap": len(set(S.pages)) if S.base else 0}

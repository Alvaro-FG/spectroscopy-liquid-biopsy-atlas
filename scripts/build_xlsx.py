"""Build the Excel workbook from the database tables (called by build.py).

The workbook mirrors the website: one tab per table, a Summary tab with live formulas,
and a Read me tab. Edit the CSV files in data/, not the workbook.
"""
import json
import sys
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation


FONT = "Arial"
F_BODY = Font(name=FONT, size=10)
F_BOLD = Font(name=FONT, size=10, bold=True)
F_HEAD = Font(name=FONT, size=10, bold=True, color="FFFFFF")
F_TITLE = Font(name=FONT, size=14, bold=True, color="1F3A5F")
F_SUB = Font(name=FONT, size=11, bold=True, color="1F3A5F")
F_LINK = Font(name=FONT, size=10, color="0563C1", underline="single")
F_NOTE = Font(name=FONT, size=9, italic=True, color="555555")
FILL_HEAD = PatternFill("solid", fgColor="1F3A5F")
FILL_SUBHEAD = PatternFill("solid", fgColor="DCE6F0")
FILL_OK = PatternFill("solid", fgColor="E2EFDA")
WRAP_TOP = Alignment(wrap_text=True, vertical="top")
TOP = Alignment(vertical="top")
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(bottom=THIN)
MAXR = 2000  # formula ranges cover future additions

DISEASE_CATS = [
    "Infectious – viral", "Infectious – bacterial/fungal", "Infectious – parasitic", "Sepsis/critical care", "Cancer",
    "Neurological", "Psychiatric/neurodevelopmental", "Metabolic/endocrine", "Renal/urological",
    "Hepatic/gastrointestinal", "Cardiovascular", "Autoimmune/rheumatic/musculoskeletal", "Respiratory",
    "Obstetric/gynaecological/reproductive", "Hematological (non-malignant)", "Ocular", "Oral/dental",
    "Multi-condition/health screening", "Other"]
BIOFLUIDS = [
    "Serum", "Plasma", "Whole blood", "Dried blood spot", "Blood cells", "Saliva", "Urine", "CSF", "Tears", "Sweat",
    "Sputum", "BAL fluid", "Swab (nasal/NP/OP)", "Gargle/mouthwash", "Exhaled breath condensate", "Synovial fluid",
    "Pleural effusion", "Ascites/peritoneal fluid", "Bile", "Amniotic fluid", "Cervicovaginal fluid",
    "Semen/seminal plasma", "Follicular fluid", "Breast milk", "Gingival crevicular fluid", "Ocular fluid",
    "Extracellular vesicles"]
TECHNIQUES = [
    "Raman", "Resonance Raman", "SERS", "SRS", "CARS", "TERS", "ATR-FTIR", "Transmission FTIR", "Transflection FTIR",
    "HT-FTIR", "FTIR microscopy/imaging", "FTIR (mode NR)", "NIR", "QCL-IR", "O-PTIR", "AFM-IR", "Field-resolved IR",
    "THz", "Photoacoustic IR"]
FAMILIES = ["Raman", "IR", "Raman+IR", "Other"]
APPROACH = ["Label-free fingerprint", "Targeted/labelled assay", "Analyte quantification", "Mixed"]
STATE = ["Dried", "Liquid", "Dried + liquid", "NR"]
VALIDATION = ["External cohort", "Independent test set", "Repeated random splits", "k-fold CV", "Leave-one-out CV",
              "Leave-one-patient-out CV", "None/training only", "Unclear"]
LEVEL = ["Patient/sample-level", "Spectrum-level", "Unclear"]
AVAIL = ["Open", "In article/SI only", "On request", "Not stated", "Restricted"]
BASIS = ["Full text", "Abstract + partial full text", "Abstract only"]
DCATS_DATA = ["Paper-linked clinical biofluid dataset", "Other clinical/biomedical dataset", "ML benchmark/collection"]
DCATS_LIB = ["Reference spectral library/database", "Band-assignment reference", "Software with bundled datasets",
             "Other-modality resource"]

# (header, key, width, kind)
P_COLS = [
    ("ID", "id", 7, "text"), ("Year", "year", 6, "year"), ("First author", "first_author", 16, "text"),
    ("Title", "title", 48, "wrap"), ("Journal", "journal", 22, "wrap"),
    ("Disease category", "disease_category", 20, "wrap"), ("Condition / comparison", "condition", 30, "wrap"),
    ("Biofluid", "biofluid", 15, "wrap"), ("Biofluid detail", "biofluid_detail", 24, "wrap"),
    ("Technique family", "technique_family", 10, "text"), ("Technique", "technique", 15, "wrap"),
    ("Approach", "approach", 16, "wrap"), ("Instrument", "instrument", 30, "wrap"),
    ("Excitation / spectral range", "excitation_or_range", 30, "wrap"), ("Sample state", "sample_state", 10, "text"),
    ("Sample preparation & acquisition", "sample_prep_conditions", 44, "wrap"),
    ("Participants", "n_participants", 11, "int"), ("Samples", "n_samples", 9, "int"), ("Spectra", "n_spectra", 9, "int"), ("How counted", "counts_basis", 28, "wrap"), ("Counts note", "counts_note", 28, "wrap"), ("Cohort", "cohort", 34, "wrap"), ("Country", "country", 12, "wrap"),
    ("Preprocessing", "preprocessing", 30, "wrap"), ("Classifier / analysis", "classifier", 24, "wrap"),
    ("Validation type", "validation_type", 18, "wrap"), ("Validation detail", "validation_detail", 30, "wrap"),
    ("Classification level", "classification_level", 15, "wrap"),
    ("Sensitivity", "sensitivity", 10, "pct"), ("Specificity", "specificity", 10, "pct"),
    ("Accuracy", "accuracy", 10, "pct"), ("AUC", "auc", 7, "auc"),
    ("Performance summary", "performance_summary", 44, "wrap"), ("Data availability", "data_availability", 12, "text"),
    ("Data link", "data_url", 28, "link"), ("Code link", "code_url", 22, "link"),
    ("Linked dataset (Open data tabs)", "linked_datasets", 12, "text"), ("Summary", "summary", 50, "wrap"),
    ("Extraction basis", "extraction_basis", 14, "wrap"), ("Spot check", "spot_check", 16, "wrap"),
    ("Notes / caveats", "notes", 36, "wrap"), ("DOI", "doi", 26, "doi"), ("Paper link", "url", 28, "link"),
    ("Free full text", "oa_url", 28, "link")]
D_COLS = [
    ("ID", "id", 7, "text"), ("Name", "name", 32, "wrap"), ("Category", "category", 22, "wrap"),
    ("Modality", "modality", 14, "wrap"), ("Sample type", "sample_type", 20, "wrap"),
    ("Clinical target / labels", "clinical_target_or_labels", 30, "wrap"), ("Size", "size", 26, "wrap"),
    ("Format", "format", 14, "wrap"), ("Host", "host", 14, "wrap"), ("Access", "access", 16, "wrap"),
    ("Licence", "license", 14, "wrap"), ("Link", "url", 34, "link"), ("Associated paper", "associated_paper", 30, "wrap"),
    ("Paper DOI", "paper_doi", 24, "doi"), ("Paper ID (Papers tab)", "paper_id", 11, "text"),
    ("Description", "description", 50, "wrap"),
    ("Link checked", "link_checked", 11, "text")]
R_COLS = [
    ("ID", "id", 7, "text"), ("Year", "year", 6, "year"), ("First author", "first_author", 16, "text"),
    ("Title", "title", 56, "wrap"), ("Journal", "journal", 24, "wrap"), ("Type", "type", 18, "wrap"),
    ("Scope", "scope", 60, "wrap"), ("DOI", "doi", 26, "doi"), ("Link", "url", 30, "link"),
    ("Free full text", "oa_url", 30, "link")]
L_COLS = [("Title / description", "title", 60, "wrap"), ("DOI or URL", "doi_or_url", 34, "doilink"),
          ("Why it may be relevant", "why", 70, "wrap"), ("Found while searching", "search_area", 22, "wrap")]
X_COLS = [("Title", "title", 70, "wrap"), ("DOI", "doi", 28, "doi"), ("Reason excluded", "reason", 80, "wrap")]
T_COLS = [
    ("ID", "id", 7, "text"), ("Registry", "registry", 13, "wrap"), ("Registry ID", "registry_id", 15, "idlink"),
    ("Acronym", "acronym", 12, "wrap"), ("Title", "title", 48, "wrap"), ("Condition", "condition", 26, "wrap"),
    ("Disease category", "disease_category", 18, "wrap"), ("Biofluid", "biofluid", 14, "wrap"),
    ("Technique family", "technique_family", 10, "text"), ("Technique", "technique", 14, "wrap"),
    ("Spectroscopy role", "spectroscopy_role", 14, "wrap"), ("Study type", "study_type", 12, "wrap"),
    ("Design", "design", 28, "wrap"), ("Purpose", "purpose", 16, "wrap"),
    ("Target enrolment", "target_enrolment", 10, "int"), ("Enrolment type", "enrolment_type", 11, "text"),
    ("Status (as registered)", "status", 16, "wrap"), ("Status group", "status_group", 18, "wrap"),
    ("Start date", "start_date", 11, "text"), ("Completion date", "completion_date", 11, "text"),
    ("Last update", "last_update", 11, "text"), ("Sponsor / institution", "sponsor", 28, "wrap"),
    ("Country", "country", 12, "wrap"), ("Sites", "sites", 7, "int"), ("Primary outcome", "primary_outcome", 36, "wrap"),
    ("Results posted", "results_posted", 9, "text"), ("Linked publications", "linked_publications", 30, "linklist"),
    ("Paper ID (Papers tab)", "db_paper_ids", 11, "wrap"), ("Summary", "summary", 50, "wrap"),
    ("Verified from", "verified_from", 13, "wrap"), ("Page read", "source_url", 30, "link"),
    ("Other IDs", "other_ids", 22, "wrap"), ("Notes", "notes", 36, "wrap")]
E_COLS = [
    ("ID", "id", 7, "text"), ("Name", "name", 32, "wrap"), ("Type", "effort_type", 20, "wrap"),
    ("Organisation", "organisation", 26, "wrap"), ("Country", "country", 12, "wrap"), ("Technique", "technique", 14, "wrap"),
    ("Biofluid", "biofluid", 14, "wrap"), ("Disease focus", "disease_focus", 24, "wrap"),
    ("Stage / status", "stage_or_status", 30, "wrap"), ("Key dates", "key_dates", 18, "wrap"),
    ("Funding", "funding", 24, "wrap"), ("Scale", "scale", 22, "wrap"), ("Description", "description", 56, "wrap"),
    ("Outputs", "outputs", 32, "linklist"), ("Paper ID (Papers tab)", "db_paper_ids", 11, "wrap"),
    ("Link", "url", 30, "link"), ("Other sources", "sources", 34, "linklist"), ("Confidence", "confidence", 11, "wrap"),
    ("Last checked", "last_verified", 11, "text"), ("Notes", "notes", 36, "wrap")]
A_COLS = [
    ("ID", "id", 7, "text"), ("Name", "name", 32, "wrap"), ("Type", "resource_type", 18, "wrap"),
    ("Year", "year", 6, "year"), ("First author", "first_author", 15, "text"), ("Title", "title", 44, "wrap"),
    ("Journal / host", "journal_or_host", 20, "wrap"), ("Techniques", "techniques", 16, "wrap"),
    ("Biofluids", "biofluids", 16, "wrap"), ("Diseases", "diseases", 20, "wrap"),
    ("Studies aggregated", "n_studies_aggregated", 10, "int"), ("Datasets / spectra", "n_datasets_or_spectra", 18, "wrap"),
    ("Search period", "search_period", 14, "wrap"), ("Pooled performance", "pooled_performance", 36, "wrap"),
    ("Risk-of-bias tool", "risk_of_bias_tool", 12, "wrap"),
    ("Study-level data", "study_level_data_available", 16, "wrap"), ("Data link", "data_url", 26, "link"),
    ("Registration", "registration", 18, "wrap"), ("Status", "status", 14, "wrap"), ("Access", "access", 12, "wrap"),
    ("Description", "description", 50, "wrap"), ("Overlap with this database", "overlap_note", 34, "wrap"),
    ("DOI", "doi", 24, "doi"), ("Link", "url", 30, "link"), ("Verified from", "verified_from", 12, "wrap"),
    ("Last checked", "last_verified", 11, "text"), ("Notes", "notes", 34, "wrap")]
STATUS_GROUPS = ["Planned or recruiting", "Active, not recruiting", "Completed", "Unknown (not updated)",
                 "Stopped early or withdrawn", "Status not reported"]
EFFORT_TYPES = ["Company/product", "Regulatory/HTA milestone", "Funded research project", "Consortium/network/society",
                "Standardisation/reference materials", "Cohort/biobank with spectroscopy",
                "Health economics/implementation", "Preprint (not peer reviewed)", "Other"]
RESOURCE_TYPES = ["Meta-analysis", "Systematic review", "Scoping review", "Umbrella review", "Bibliometric analysis",
                  "Tabulated narrative review", "Registered review protocol", "Dataset hub/benchmark", "Spectral library",
                  "Literature database/knowledge base", "Foundation-model corpus", "Data standard/FAIR initiative"]
ROLES = ["Primary index test", "Secondary or exploratory outcome"]
PURPOSES = ["Diagnosis", "Screening/early detection", "Prognosis/monitoring", "Treatment response", "Other"]


def is_url(v):
    return isinstance(v, str) and v.startswith(("http://", "https://"))


def write_table(ws, cols, rows, row_height=40):
    for j, (h, _, w, _) in enumerate(cols, 1):
        c = ws.cell(row=1, column=j, value=h)
        c.font, c.fill, c.alignment = F_HEAD, FILL_HEAD, Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.row_dimensions[1].height = 30
    for i, r in enumerate(rows, 2):
        for j, (_, k, _, kind) in enumerate(cols, 1):
            v = r.get(k)
            if isinstance(v, list):
                v = "; ".join(str(x) for x in v if x not in (None, ""))
            if v == "NR" and kind in ("int", "year"):
                v = None
            if k == "link_checked":
                v = {"Yes": "Opened", "No (link failed)": "Not opened (fetch failed)", "No": "Not opened"}.get(v, v)
            if v in (None, ""):
                v = None
            c = ws.cell(row=i, column=j)
            c.font, c.alignment = F_BODY, TOP
            if kind == "pct" and v is not None:
                c.value, c.number_format = round(float(v) / 100, 4), "0.0%"
            elif kind == "auc" and v is not None:
                c.value, c.number_format = float(v), "0.00"
            elif kind == "int" and v is not None:
                try:
                    c.value, c.number_format = int(float(str(v).replace(",", ""))), "#,##0"
                except ValueError:
                    c.value = v
            elif kind == "year" and v is not None:
                try:
                    c.value, c.number_format = int(v), "0"
                except ValueError:
                    c.value = v
            elif kind == "doi" and v:
                c.value, c.hyperlink, c.font = v, f"https://doi.org/{v}", F_LINK
            elif kind == "doilink" and v:
                url = v if is_url(v) else (f"https://doi.org/{v}" if str(v).startswith("10.") else None)
                c.value = v
                if url:
                    c.hyperlink, c.font = url, F_LINK
            elif kind == "link" and v:
                c.value = v
                if is_url(v):
                    c.hyperlink, c.font = v, F_LINK
                c.alignment = TOP
            elif kind == "idlink" and v:
                c.value = v
                if is_url(r.get("url")):
                    c.hyperlink, c.font = r["url"], F_LINK
            elif kind == "linklist" and v:
                c.value, c.alignment = v, WRAP_TOP
                first = str(v).split("; ")[0].strip()
                url = first if is_url(first) else (f"https://doi.org/{first}" if first.startswith("10.") else None)
                if url:
                    c.hyperlink, c.font = url, F_LINK
            else:
                c.value = v
                if kind == "wrap":
                    c.alignment = WRAP_TOP
        ws.row_dimensions[i].height = row_height
    ws.freeze_panes = "E2" if cols is P_COLS else "C2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{max(2, len(rows) + 1)}"


def build_workbook(M, OUT, VS=None, VS3=None, intro=None):
    """Write the workbook. M maps table names to lists of row dicts (CSV strings are fine)."""
    VS = VS or {}
    VS3 = VS3 or {}
    wb = Workbook()
    readme = wb.active
    readme.title = "Read me"
    papers = M["papers"]
    ws_p = wb.create_sheet("Papers")
    write_table(ws_p, P_COLS, papers)
    for i, r in enumerate(papers, 2):
        if str(r.get("spot_check", "")).startswith("Checked – OK"):
            ws_p.cell(row=i, column=[k for _, k, _, _ in P_COLS].index("spot_check") + 1).fill = FILL_OK

    data_rows = [d for d in M["datasets"] if d["category"] in DCATS_DATA or d["category"] not in DCATS_LIB]
    lib_rows = [d for d in M["datasets"] if d["category"] in DCATS_LIB]
    ws_d = wb.create_sheet("Open datasets")
    write_table(ws_d, D_COLS, data_rows, 52)
    ws_l = wb.create_sheet("Spectral libraries & tools")
    write_table(ws_l, D_COLS, lib_rows, 52)
    ws_r = wb.create_sheet("Reviews & methods")
    write_table(ws_r, R_COLS, M["reviews"], 36)
    NEW_TABS = []
    if M.get("registered_studies"):
        ws_t = wb.create_sheet("Registered studies")
        write_table(ws_t, T_COLS, M["registered_studies"], 48)
        NEW_TABS.append(("Registered studies", T_COLS, M["registered_studies"]))
    if M.get("ongoing_efforts"):
        ws_e = wb.create_sheet("Ongoing efforts")
        write_table(ws_e, E_COLS, M["ongoing_efforts"], 52)
        NEW_TABS.append(("Ongoing efforts", E_COLS, M["ongoing_efforts"]))
    if M.get("aggregators"):
        ws_a = wb.create_sheet("Aggregating resources")
        write_table(ws_a, A_COLS, M["aggregators"], 52)
        NEW_TABS.append(("Aggregating resources", A_COLS, M["aggregators"]))
    ws_s = wb.create_sheet("Summary")
    if M.get("leads"):
        ws_ld = wb.create_sheet("Leads to screen")
        write_table(ws_ld, L_COLS, M["leads"], 32)
    if M.get("excluded"):
        ws_x = wb.create_sheet("Excluded")
        write_table(ws_x, X_COLS, M["excluded"], 32)

    # ---------- vocabularies + dropdowns ----------
    ws_v = wb.create_sheet("Vocabularies")
    vocabs = [("Disease category", DISEASE_CATS), ("Biofluid (use '; ' between several)", BIOFLUIDS),
              ("Technique (use '; ' between several)", TECHNIQUES), ("Technique family", FAMILIES), ("Approach", APPROACH),
              ("Sample state", STATE), ("Validation type", VALIDATION), ("Classification level", LEVEL),
              ("Data availability", AVAIL), ("Extraction basis", BASIS),
              ("Dataset category", DCATS_DATA + DCATS_LIB), ("Registration status group", STATUS_GROUPS),
              ("Spectroscopy role", ROLES), ("Study purpose", PURPOSES), ("Effort type", EFFORT_TYPES),
              ("Aggregating resource type", RESOURCE_TYPES)]
    vref = {}
    for j, (name, vals) in enumerate(vocabs, 1):
        col = get_column_letter(j)
        h = ws_v.cell(row=1, column=j, value=name)
        h.font, h.fill, h.alignment = F_HEAD, FILL_HEAD, Alignment(wrap_text=True, vertical="center")
        ws_v.column_dimensions[col].width = 30
        for i, v in enumerate(vals, 2):
            ws_v.cell(row=i, column=j, value=v).font = F_BODY
        vref[name.split(" (")[0]] = f"Vocabularies!${col}$2:${col}${len(vals) + 1}"
    ws_v.row_dimensions[1].height = 30
    ws_v.freeze_panes = "A2"

    pcol = {k: get_column_letter(j) for j, (_, k, _, _) in enumerate(P_COLS, 1)}
    for key, vname in [("disease_category", "Disease category"), ("technique_family", "Technique family"),
                       ("approach", "Approach"), ("sample_state", "Sample state"), ("validation_type", "Validation type"),
                       ("classification_level", "Classification level"), ("data_availability", "Data availability"),
                       ("extraction_basis", "Extraction basis")]:
        dv = DataValidation(type="list", formula1=f"={vref[vname]}", allow_blank=True, showErrorMessage=False)
        ws_p.add_data_validation(dv)
        dv.add(f"{pcol[key]}2:{pcol[key]}{MAXR}")
    for tab, cols, dvs in [("Registered studies", T_COLS, [("disease_category", "Disease category"),
                                                           ("technique_family", "Technique family"),
                                                           ("status_group", "Registration status group"),
                                                           ("spectroscopy_role", "Spectroscopy role"),
                                                           ("purpose", "Study purpose")]),
                           ("Ongoing efforts", E_COLS, [("effort_type", "Effort type")]),
                           ("Aggregating resources", A_COLS, [("resource_type", "Aggregating resource type")])]:
        if tab not in wb.sheetnames:
            continue
        colmap = {k: get_column_letter(j) for j, (_, k, _, _) in enumerate(cols, 1)}
        for key, vname in dvs:
            dv = DataValidation(type="list", formula1=f"={vref[vname]}", allow_blank=True, showErrorMessage=False)
            wb[tab].add_data_validation(dv)
            dv.add(f"{colmap[key]}2:{colmap[key]}1000")

    # ---------- summary (live formulas) ----------
    P = "Papers"
    rng = lambda k: f"{P}!${pcol[k]}$2:${pcol[k]}${MAXR}"  # noqa: E731
    ws_s.column_dimensions["A"].width = 40
    for c in "BCDEFG":
        ws_s.column_dimensions[c].width = 13
    ws_s["A1"] = "Database summary (live counts from the Papers and data tabs)"
    ws_s["A1"].font = F_TITLE
    ws_s["A2"] = "All counts are formulas, so they update when rows are added or edited (ranges cover rows 2–2000)."
    ws_s["A2"].font = F_NOTE
    row = 4


    def header(r, labels):
        for j, lab in enumerate(labels):
            c = ws_s.cell(row=r, column=1 + j, value=lab)
            c.font, c.fill = F_BOLD, FILL_SUBHEAD
            c.alignment = Alignment(wrap_text=True, vertical="center")


    def section(title):
        nonlocal row
        ws_s.cell(row=row, column=1, value=title).font = F_SUB
        row += 1


    section("Totals")
    for lab, f in ([("Primary papers", f"=COUNTA({P}!$A$2:$A${MAXR})"),
                   ("Open datasets (paper-linked, clinical, benchmarks)", "=COUNTA('Open datasets'!$A$2:$A$1000)"),
                   ("Spectral libraries, references & tools", "=COUNTA('Spectral libraries & tools'!$A$2:$A$1000)"),
                   ("Reviews, protocols & methods papers", "=COUNTA('Reviews & methods'!$A$2:$A$1000)")]
                  + [(lab, f"=COUNTA('{tab}'!$A$2:$A$1000)") for lab, tab in
                     [("Registered clinical studies", "Registered studies"), ("Ongoing efforts", "Ongoing efforts"),
                      ("Aggregating resources", "Aggregating resources")] if tab in wb.sheetnames]):
        ws_s.cell(row=row, column=1, value=lab).font = F_BODY
        c = ws_s.cell(row=row, column=2, value=f)
        c.font, c.number_format = F_BODY, "#,##0"
        row += 1
    row += 1

    section("Papers by disease category and technique family")
    header(row, ["Disease category"] + FAMILIES + ["Total"])
    hr = row
    row += 1
    first = row
    for cat in DISEASE_CATS:
        ws_s.cell(row=row, column=1, value=cat).font = F_BODY
        for j, fam in enumerate(FAMILIES, 2):
            col = get_column_letter(j)
            ws_s.cell(row=row, column=j, value=f'=COUNTIFS({rng("disease_category")},$A{row},{rng("technique_family")},{col}${hr})').font = F_BODY
        ws_s.cell(row=row, column=len(FAMILIES) + 2, value=f'=COUNTIF({rng("disease_category")},$A{row})').font = F_BOLD
        row += 1
    ws_s.cell(row=row, column=1, value="Total").font = F_BOLD
    for j in range(2, len(FAMILIES) + 3):
        col = get_column_letter(j)
        ws_s.cell(row=row, column=j, value=f"=SUM({col}{first}:{col}{row - 1})").font = F_BOLD
    row += 2


    def token_section(title, label, vocab, key):
        nonlocal row
        section(title)
        header(row, [label, "Papers"])
        row += 1
        for v in vocab:
            ws_s.cell(row=row, column=1, value=v).font = F_BODY
            ws_s.cell(row=row, column=2,
                      value=f'=SUMPRODUCT(--ISNUMBER(FIND("; "&$A{row}&";","; "&{rng(key)}&";")))').font = F_BODY
            row += 1
        ws_s.cell(row=row, column=1, value="A paper using several counts once under each.").font = F_NOTE
        row += 2


    token_section("Papers by biofluid", "Biofluid", BIOFLUIDS, "biofluid")
    token_section("Papers by technique", "Technique", TECHNIQUES, "technique")


    def exact_section(title, label, vocab, key):
        nonlocal row
        section(title)
        header(row, [label, "Papers"])
        row += 1
        for v in vocab:
            ws_s.cell(row=row, column=1, value=v).font = F_BODY
            ws_s.cell(row=row, column=2, value=f'=COUNTIF({rng(key)},$A{row})').font = F_BODY
            row += 1
        row += 1


    exact_section("Validation scheme (strongest reported)", "Validation type", VALIDATION, "validation_type")
    exact_section("Level at which performance was reported", "Classification level", LEVEL, "classification_level")
    exact_section("Data availability", "Data availability", AVAIL, "data_availability")
    exact_section("How the record was extracted", "Extraction basis", BASIS, "extraction_basis")

    section("Publication year")
    header(row, ["Period", "From", "To", "Papers"])
    row += 1
    for a, b in [(1990, 2010), (2011, 2015), (2016, 2020), (2021, 2023), (2024, 2026)]:
        ws_s.cell(row=row, column=1, value=f"{a}–{b}").font = F_BODY
        ws_s.cell(row=row, column=2, value=a).font = F_BODY
        ws_s.cell(row=row, column=3, value=b).font = F_BODY
        ws_s.cell(row=row, column=4,
                  value=f'=COUNTIFS({rng("year")},">="&B{row},{rng("year")},"<="&C{row})').font = F_BODY
        row += 1
    row += 1

    section("Reported headline performance (as published; not comparable across studies)")
    header(row, ["Metric", "Papers reporting", "Median", "Min", "Max"])
    row += 1
    for lab, key, fmt in [("Sensitivity", "sensitivity", "0.0%"), ("Specificity", "specificity", "0.0%"),
                          ("Accuracy", "accuracy", "0.0%"), ("AUC", "auc", "0.00")]:
        ws_s.cell(row=row, column=1, value=lab).font = F_BODY
        ws_s.cell(row=row, column=2, value=f"=COUNT({rng(key)})").font = F_BODY
        for j, fn in [(3, "MEDIAN"), (4, "MIN"), (5, "MAX")]:
            c = ws_s.cell(row=row, column=j, value=f"=IF(COUNT({rng(key)})=0,\"\",{fn}({rng(key)}))")
            c.font, c.number_format = F_BODY, fmt
        row += 1
    ws_s.cell(row=row, column=1,
              value="Headline = main comparison on the most independent data reported (external > test > CV). "
                    "Small pilot studies and spectrum-level splits inflate these figures.").font = F_NOTE


    def other_tab_section(title, label, tab, cols, key, vocab, note=None):
        nonlocal row
        if tab not in wb.sheetnames:
            return
        colmap = {k: get_column_letter(j) for j, (_, k, _, _) in enumerate(cols, 1)}
        section(title)
        header(row, [label, "Records"])
        row += 1
        first_r = row
        for v in vocab:
            ws_s.cell(row=row, column=1, value=v).font = F_BODY
            ws_s.cell(row=row, column=2, value=f"=COUNTIF('{tab}'!${colmap[key]}$2:${colmap[key]}$1000,$A{row})").font = F_BODY
            row += 1
        ws_s.cell(row=row, column=1, value="Total").font = F_BOLD
        ws_s.cell(row=row, column=2, value=f"=SUM(B{first_r}:B{row - 1})").font = F_BOLD
        row += 1
        if note:
            ws_s.cell(row=row, column=1, value=note).font = F_NOTE
            row += 1
        row += 1


    def tokens_in(rows, key):
        seen = []
        for rr in rows:
            for t in str(rr.get(key) or "").split("; "):
                t = t.strip()
                if t and t != "NR" and t not in seen:
                    seen.append(t)
        return seen


    row += 2
    TS = M.get("registered_studies", [])
    other_tab_section("Registered studies by status", "Status group", "Registered studies", T_COLS, "status_group",
                      STATUS_GROUPS, "'Unknown' = past its expected completion date without a registry update.")
    other_tab_section("Registered studies by technique family", "Technique family", "Registered studies", T_COLS,
                      "technique_family", FAMILIES)
    other_tab_section("Registered studies by disease category", "Disease category", "Registered studies", T_COLS,
                      "disease_category", DISEASE_CATS)
    other_tab_section("Registered studies by registry", "Registry", "Registered studies", T_COLS, "registry",
                      sorted({t.get("registry", "NR") for t in TS}, key=lambda x: (-sum(t.get("registry") == x for t in TS), x)))
    other_tab_section("Registered studies by country", "Country", "Registered studies", T_COLS, "country",
                      sorted({t.get("country", "NR") for t in TS}, key=lambda x: (-sum(t.get("country") == x for t in TS), x)),
                      "Multi-country studies are listed under their combined country entry.")
    other_tab_section("Ongoing efforts by type", "Type", "Ongoing efforts", E_COLS, "effort_type", EFFORT_TYPES)
    other_tab_section("Aggregating resources by type", "Type", "Aggregating resources", A_COLS, "resource_type",
                      RESOURCE_TYPES)
    ws_s.freeze_panes = "A4"

    # ---------- read me ----------
    ws = readme
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 120
    r = 1
    ws.cell(row=r, column=1, value="Clinical vibrational spectroscopy of biofluids — papers and open-data database").font = F_TITLE
    r += 1
    ws.cell(row=r, column=1, value=intro or (f"Generated {date.today():%d %B %Y}. Verify critical values against the "
                                               "original papers.")).font = F_NOTE
    r += 2


    def kv(label, text, bold=False):
        nonlocal r
        a = ws.cell(row=r, column=1, value=label)
        a.font, a.alignment = F_BOLD, TOP
        b = ws.cell(row=r, column=2, value=text)
        b.font, b.alignment = (F_BOLD if bold else F_BODY), WRAP_TOP
        r += 1


    def head(text):
        nonlocal r
        c = ws.cell(row=r, column=1, value=text)
        c.font = F_SUB
        r += 1


    head("Contents")
    kv("Primary papers", f"=COUNTA(Papers!$A$2:$A${MAXR})")
    kv("Open datasets", "=COUNTA('Open datasets'!$A$2:$A$1000)")
    kv("Spectral libraries & tools", "=COUNTA('Spectral libraries & tools'!$A$2:$A$1000)")
    kv("Reviews & methods", "=COUNTA('Reviews & methods'!$A$2:$A$1000)")
    n_kv = 4
    for tab in ("Registered studies", "Ongoing efforts", "Aggregating resources"):
        if tab in wb.sheetnames:
            kv(tab, f"=COUNTA('{tab}'!$A$2:$A$1000)")
            n_kv += 1
    for rr in range(r - n_kv, r):
        ws.cell(row=rr, column=2).alignment = Alignment(horizontal="left", vertical="top")
    r += 1
    head("Tabs")
    tabs = [("Papers", "One row per primary study: disease, biofluid, technique, instrument, measurement conditions, cohort, "
                       "classifier, validation, headline performance, data availability, links and a short summary."),
            ("Open datasets", "Openly downloadable (or on-request, where clinically important) spectral datasets: paper-linked "
                              "clinical biofluid data, other biomedical sets (pathogens, cells, EVs) and ML benchmark collections."),
            ("Spectral libraries & tools", "Reference spectral libraries/databases (Raman, IR, others), band-assignment "
                                           "references, software packages that bundle datasets, and other-modality resources."),
            ("Reviews & methods", "Key reviews, protocols and pre-analytical/standardisation studies."),
            ("Registered studies", "Clinical studies registered in trial registries (ClinicalTrials.gov, ISRCTN, ChiCTR and others) "
                                   "that use biofluid vibrational spectroscopy as a diagnostic or monitoring test: registry ID and "
                                   "link, condition, biofluid, technique, design, target enrolment, status, dates, sponsor, "
                                   "country and any resulting papers. Most are work in progress."),
            ("Ongoing efforts", "Translation efforts outside registries: companies and products, regulatory and HTA milestones, "
                                "funded projects, consortia and standardisation work, large cohorts, health-economic and "
                                "implementation studies, and notable recent preprints."),
            ("Aggregating resources", "Existing compilations of many studies or datasets: meta-analyses, systematic, scoping "
                                      "and bibliometric reviews (with whether per-study tables are available), registered "
                                      "review protocols, and multi-study data hubs, benchmarks and standards."),
            ("Summary", "Live counts by disease, technique family, biofluid, technique, validation, data availability and year."),
            ("Leads to screen", "Relevant-looking papers/datasets found during the search but not yet extracted or verified."),
            ("Excluded", "Records removed after checking (e.g. animal or tissue samples)."),
            ("Vocabularies", "Controlled terms used in the Papers tab (drop-downs use these lists).")]
    for t, d in tabs:
        if t in wb.sheetnames:
            kv(t, d)
    r += 1
    head("Scope")
    kv("Included", "Primary studies on HUMAN biofluids (serum, plasma, whole blood, dried blood spots, blood cells, saliva, urine, "
                   "CSF, tears, sputum/BAL, swabs, synovial fluid, effusions, bile, amniotic/cervicovaginal/seminal/follicular "
                   "fluid, and extracellular vesicles from these) analysed by vibrational spectroscopy (Raman, resonance Raman, "
                   "SERS, SRS/CARS, ATR/transmission/HT-FTIR, NIR, QCL-IR, O-PTIR, field-resolved IR) to detect, diagnose, stage or "
                   "monitor a disease or condition. Any publication year.")
    kv("Excluded", "Tissue and biopsies, cell lines, animal models, in vivo/transcutaneous skin measurements, gas-phase breath, "
                   "cultured isolates (their datasets are listed under Open datasets where useful), and non-vibrational methods "
                   "(NMR, MS, fluorescence) in the Papers tab.")
    kv("Coverage", "Broad but not exhaustive: this field has thousands of papers. Searches covered infections (incl. COVID-19), "
                   "cancers (blood and other fluids), neurological/psychiatric, metabolic/renal/hepatic/cardiovascular, "
                   "rheumatic, respiratory, ocular, oral, obstetric and haematological conditions, prioritising landmark, "
                   "large-cohort and recent (2019–2026) studies. See 'Leads to screen' for papers found but not yet extracted.")
    r += 1
    head("How to read the Papers tab")
    kv("NR", "Not reported in the source that was read (often because only the abstract was accessible). Blank numeric cells "
             "mean the metric was not reported.")
    kv("Extraction basis", "'Full text' = methods and results read in the paper; 'Abstract only' = details limited to the "
                           "abstract (instrument and conditions are often missing for these). Paywalled papers are usually "
                           "abstract-only.")
    kv("Headline performance", "Sensitivity, specificity, accuracy (shown as %) and AUC for the main diagnostic comparison, "
                               "taken from the most independent evaluation the authors report (external cohort > independent "
                               "test set > cross-validation > training). Other results are in 'Performance summary'. Values "
                               "are as published, not re-computed.")
    kv("Classification level", "Whether performance was computed per patient/sample or per spectrum. Spectrum-level splits "
                               "can place spectra from the same person in both training and test sets and overstate accuracy.")
    kv("Validation type", "Strongest validation reported; details in 'Validation detail'.")
    kv("Spot check", "A random sample of records was re-checked independently against the source; corrections were applied. "
                     "Blank = not in the sample.")
    if VS:
        kv("Spot-check result", VS.get("text", ""))
    kv("Multi-valued cells", "Biofluid and Technique may hold several terms separated by '; ' (e.g. 'Serum; Urine'). The "
                             "Summary counts use exact, case-sensitive matches to the Vocabularies terms.")
    r += 1
    head("Adding rows")
    kv("Papers", "Add new studies below the last row and use the drop-downs for the controlled columns. The Summary "
                 "updates automatically (formula ranges run to row 2000).")
    r += 1
    if NEW_TABS:
        head("Work in progress and aggregators")
        kv("Registered studies", "Found by searching registries directly and through search engines and mirror sites "
                                 "(ClinicalTrials.gov's own search and API could not be read automatically). Status, "
                                 "enrolment and dates are as registered on the day checked; registries are often not "
                                 "updated, so 'Recruiting' or 'Unknown' entries may have finished. 'Verified from' says "
                                 "whether the registry page itself, a mirror, a registry PDF or only a search snippet was read.")
        kv("Status group", "Registry statuses grouped for counting: planned or recruiting; active, not recruiting; "
                           "completed; unknown (past due without update); stopped early or withdrawn.")
        kv("Ongoing efforts", "Company and product information is as stated by the company unless a regulator or funder "
                              "page confirms it; 'Confidence' rates the sources (High = primary source).")
        kv("Aggregating resources", "Pooled figures are as reported by each review. 'Overlap with this database' estimates "
                                    "how many of a review's included studies are already in the Papers tab, where its "
                                    "per-study table could be read.")
        if VS3:
            kv("Spot check (new tabs)", VS3.get("text", ""))
        r += 1
    head("Search notes")
    kv("Sources", "PubMed/PMC and Europe PMC records, publisher pages, medRxiv/bioRxiv/arXiv, Google-Scholar-style web "
                  "searches, and data repositories (Zenodo, Figshare, Mendeley Data, Kaggle, GitHub, Dryad, OSF).")
    kv("Limitations", "Web search and page-fetch quotas, publisher paywalls and a PubMed Central captcha limited full-text access "
                      "for some records; these are marked 'Abstract only'. Performance figures and cohort sizes should be "
                      "confirmed in the original paper before citing.")
    head("Licence and credit")
    kv("Licence", "CC BY 4.0 for this compilation: the selection of records, the columns and vocabularies, and the summaries "
                  "and notes written for it. Reuse with credit, a link to the licence and a note of any changes.")
    kv("Credit", "Cite this database and the original studies and datasets you rely on. Figures here are the authors' reported "
                 "results: check them in the original paper and cite that paper.")
    kv("Not covered", "The papers, preprints, registry records and datasets described belong to their authors and publishers. "
                      "No copies of other groups' data are included; each dataset is linked with the licence its owners state.")
    for rr in range(1, r + 1):
        ws.row_dimensions[rr].height = None
    ws.sheet_view.showGridLines = False

    for sh in wb.worksheets:
        sh.sheet_properties.tabColor = {"Read me": "1F3A5F", "Papers": "2E75B6", "Open datasets": "548235",
                                        "Spectral libraries & tools": "70AD47", "Reviews & methods": "BF8F00",
                                        "Summary": "7030A0", "Registered studies": "C55A11",
                                        "Ongoing efforts": "ED7D31", "Aggregating resources": "F4B183"}.get(sh.title, "A6A6A6")
    for name in ("Read me", "Summary"):
        sh = wb[name]
        sh.page_setup.orientation = "landscape"
        sh.page_setup.fitToWidth, sh.page_setup.fitToHeight = 1, 0
        sh.sheet_properties.pageSetUpPr.fitToPage = True
    for sh in wb.worksheets:
        if sh.title not in ("Read me", "Summary"):
            sh.page_setup.orientation = "landscape"
            sh.print_title_rows = "1:1"
    wb.save(OUT)
    print("saved", OUT, {s.title: s.max_row for s in wb.worksheets})


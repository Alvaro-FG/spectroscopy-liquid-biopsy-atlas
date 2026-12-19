# Data dictionary

Generated from `scripts/schema.py` by `scripts/build.py`. Do not edit by hand.

Conventions:
- Several values in one cell are separated by `; ` (semicolon and space).
- `NR` means not reported in the source that was read. Leave numeric cells blank when not reported.
- Percentages are 0-100; AUC is 0-1. Dates are `YYYY-MM-DD` (or `YYYY-MM`, `YYYY`).
- DOIs are written without the `https://doi.org/` prefix.
- Vocabulary columns accept the values listed at the end; `Other: ...` is allowed in multi-value columns.

## Published studies (`data/papers.csv`)

One row per primary study that used vibrational spectroscopy of a human biofluid to detect, diagnose, stage or monitor a disease or condition.

| Column | Type | Required | Description |
|---|---|---|---|
| `id` | id | yes | Study ID: P followed by a number (P001). |
| `year` | year | yes | Publication year. |
| `first_author` | text | yes | First author's surname and initials, e.g. 'Brennan PM'. |
| `title` | text | yes | Full title of the paper. |
| `journal` | text |  | Journal or preprint server. |
| `doi` | doi |  | DOI without the https://doi.org/ prefix. |
| `url` | url |  | Link to the paper. |
| `oa_url` | url |  | Free full-text link, if one exists. |
| `disease_category` | enum (disease_category) | yes | Disease area. |
| `condition` | text | yes | Condition and comparison, e.g. 'Lung cancer vs healthy controls'. |
| `biofluid` | multi (biofluid) | yes | Biofluid(s) analysed. |
| `biofluid_detail` | text |  | Sample type and handling in more detail. |
| `technique_family` | enum (technique_family) | yes | Raman, IR or Raman+IR. |
| `technique` | multi (technique) | yes | Technique(s) used. |
| `approach` | enum (approach) |  | Label-free fingerprint, targeted assay, analyte quantification or mixed. |
| `instrument` | text |  | Instrument make and model, substrate or accessory. |
| `excitation_or_range` | text |  | Laser wavelength and power (Raman) or spectral range and resolution (IR). |
| `sample_state` | enum (sample_state) |  | Dried, liquid, both, or NR. |
| `sample_prep_conditions` | text |  | Sample preparation and acquisition conditions. |
| `n_participants` | int |  | Number of distinct people (patients, controls, volunteers) in the analysed dataset, all groups combined. Blank if not reported. |
| `n_samples` | int |  | Number of biofluid specimens measured. Repeat collections from the same person count separately; technical replicates do not. Blank if not reported. |
| `n_spectra` | int |  | Total number of spectra in the analysed dataset, all groups combined. Computed when the paper states samples and spectra per sample. Blank if not reported. |
| `counts_basis` | text |  | Where each of the three counts came from (abstract, full text, earlier extraction) or whether it was assumed as one sample per person. |
| `counts_note` | text |  | How a count was derived or why it is blank, in plain words. |
| `cohort` | text |  | Cohort breakdown by group. |
| `country` | text |  | Country or countries of the cohort. |
| `preprocessing` | text |  | Spectral preprocessing. |
| `classifier` | text |  | Classifier or analysis method. |
| `validation_type` | enum (validation_type) | yes | Strongest validation reported. |
| `validation_detail` | text |  | How validation was done. |
| `classification_level` | enum (classification_level) | yes | Whether performance was computed per patient or per spectrum. |
| `sensitivity` | pct |  | Headline sensitivity, %. |
| `specificity` | pct |  | Headline specificity, %. |
| `accuracy` | pct |  | Headline accuracy, %. |
| `auc` | auc |  | Headline AUC, 0-1. |
| `performance_summary` | text |  | Other results and context for the headline figures. |
| `data_availability` | enum (data_availability) | yes | Whether the spectra are available. |
| `data_url` | url |  | Link to the data, if available. |
| `code_url` | url |  | Link to the code, if available. |
| `linked_datasets` | refs (datasets) |  | Matching dataset IDs in datasets.csv. |
| `summary` | text | yes | One- or two-sentence summary in our own words. |
| `extraction_basis` | enum (extraction_basis) | yes | Whether the record was extracted from the full text or the abstract. |
| `notes` | text |  | Caveats and other notes. |
| `search_area` | text |  | Search stream the record came from. |
| `spot_check` | text |  | Result of an independent re-check, if the record was sampled. |
| `added` | date | yes | Date the record was added (YYYY-MM-DD). |

## Open datasets, spectral libraries and tools (`data/datasets.csv`)

Open spectral datasets (paper-linked and other), reference libraries, band-assignment references and software with bundled data.

| Column | Type | Required | Description |
|---|---|---|---|
| `id` | id | yes | Dataset ID: D followed by a number. |
| `name` | text | yes | Dataset or resource name. |
| `category` | enum (dataset_category) | yes | Kind of resource. |
| `modality` | text |  | Spectroscopy modality. |
| `sample_type` | text |  | Sample type. |
| `clinical_target_or_labels` | text |  | Clinical target or labels. |
| `size` | text |  | Number of spectra, samples or participants. |
| `format` | text |  | File formats. |
| `host` | text |  | Where it is hosted. |
| `access` | text |  | Open, on request, registration, etc. |
| `license` | text |  | Licence. |
| `url` | url |  | Link (leave blank only if the deposit could not be located). |
| `associated_paper` | text |  | Paper the dataset belongs to. |
| `paper_doi` | doi |  | DOI of that paper. |
| `paper_id` | refs (papers) |  | Matching study ID in papers.csv. |
| `description` | text |  | What it contains. |
| `link_checked` | text |  | Whether the link was opened and confirmed. |
| `search_area` | text |  | Search stream the record came from. |
| `added` | date | yes | Date added. |

## Reviews and methods papers (`data/reviews.csv`)

Key reviews, protocols, pre-analytical and standardisation studies, and database or software papers.

| Column | Type | Required | Description |
|---|---|---|---|
| `id` | id | yes | Review ID: R followed by a number. |
| `year` | year |  | Publication year. |
| `first_author` | text |  | First author. |
| `title` | text | yes | Title. |
| `journal` | text |  | Journal. |
| `doi` | doi |  | DOI. |
| `url` | url |  | Link. |
| `oa_url` | url |  | Free full-text link. |
| `type` | enum (review_type) | yes | Kind of paper. |
| `scope` | text |  | What it covers. |
| `search_area` | text |  | Search stream the record came from. |
| `added` | date | yes | Date added. |

## Registered studies (`data/registered_studies.csv`)

Clinical studies in trial registries (and a few ethics-approval records) that use biofluid vibrational spectroscopy as a diagnostic or monitoring test.

| Column | Type | Required | Description |
|---|---|---|---|
| `id` | id | yes | Record ID: T followed by a number. |
| `registry` | text | yes | Registry name; non-registry records say so. |
| `registry_id` | text | yes | Identifier in that registry (NCT..., ISRCTN..., ChiCTR...). |
| `other_ids` | text |  | Secondary identifiers. |
| `acronym` | text |  | Study acronym. |
| `title` | text | yes | Title as registered. |
| `condition` | text |  | Condition as registered. |
| `disease_category` | enum (disease_category) | yes | Disease area. |
| `biofluid` | multi (biofluid) | yes | Biofluid(s). |
| `technique` | multi (technique) | yes | Technique(s). |
| `technique_family` | enum (technique_family) | yes | Raman, IR or Raman+IR. |
| `spectroscopy_role` | enum (spectroscopy_role) |  | Primary index test or secondary outcome. |
| `study_type` | text |  | Observational or interventional. |
| `design` | text |  | Study design. |
| `purpose` | enum (purpose) |  | Diagnosis, screening, monitoring, etc. |
| `target_enrolment` | int |  | Target or actual enrolment. |
| `enrolment_type` | text |  | Anticipated or actual. |
| `status` | text | yes | Status as written in the registry. |
| `status_group` | enum (status_group) |  | Grouped status for counting; filled in automatically if blank. |
| `start_date` | date |  | Start date as registered. |
| `completion_date` | date |  | Completion date as registered (often an estimate). |
| `last_update` | date |  | Date the registry record was last updated by the sponsor. |
| `sponsor` | text |  | Lead sponsor or institution. |
| `country` | text |  | Country or countries. |
| `sites` | int |  | Number of sites. |
| `primary_outcome` | text |  | Primary outcome, paraphrased. |
| `results_posted` | text |  | Whether results are posted on the registry. |
| `linked_publications` | text |  | Resulting or related publications. |
| `db_paper_ids` | refs (papers) |  | Matching study IDs in papers.csv. |
| `url` | url | yes | Registry record. |
| `source_url` | url |  | Page actually read (registry, mirror or PDF). |
| `verified_from` | text |  | Registry page, mirror page, registry PDF or search snippet. |
| `summary` | text |  | One- or two-sentence summary. |
| `notes` | text |  | Notes and caveats. |
| `last_checked` | date | yes | Date we last checked the registry record. |
| `added` | date | yes | Date added. |

## Ongoing efforts (`data/ongoing_efforts.csv`)

Companies and products, regulatory milestones, funded projects, networks, standardisation work, cohorts, health-economic studies and notable preprints.

| Column | Type | Required | Description |
|---|---|---|---|
| `id` | id | yes | Record ID: E followed by a number. |
| `name` | text | yes | Name of the effort. |
| `effort_type` | enum (effort_type) | yes | Kind of effort. |
| `organisation` | text |  | Lead organisation(s). |
| `country` | text |  | Country or countries. |
| `technique` | text |  | Technique(s). |
| `biofluid` | text |  | Biofluid(s). |
| `disease_focus` | text |  | Disease focus. |
| `stage_or_status` | text | yes | Stage or status, with dates. |
| `key_dates` | text |  | Key dates. |
| `funding` | text |  | Funder and amount, if stated. |
| `scale` | text |  | Cohort size, partners, sites. |
| `description` | text | yes | What it is, in our own words. |
| `outputs` | text |  | Key publications or other outputs. |
| `db_paper_ids` | refs (papers) |  | Matching study IDs in papers.csv. |
| `url` | url | yes | Main link. |
| `sources` | list |  | Other sources read, separated by '; '. |
| `confidence` | enum (confidence) |  | High = primary source; Medium = reputable secondary; Low = indirect. |
| `last_verified` | date |  | Date the information was last checked. |
| `notes` | text |  | Notes. |
| `added` | date | yes | Date added. |

## Aggregating resources (`data/aggregating_resources.csv`)

Meta-analyses, systematic and scoping reviews, review protocols and multi-study data resources.

| Column | Type | Required | Description |
|---|---|---|---|
| `id` | id | yes | Record ID: A followed by a number. |
| `name` | text | yes | Short name. |
| `title` | text |  | Full title. |
| `resource_type` | enum (resource_type) | yes | Kind of resource. |
| `first_author` | text |  | First author or organisation. |
| `year` | year |  | Year. |
| `journal_or_host` | text |  | Journal or host. |
| `doi` | doi |  | DOI. |
| `url` | url | yes | Link. |
| `techniques` | text |  | Techniques covered. |
| `biofluids` | text |  | Biofluids covered. |
| `diseases` | text |  | Diseases covered. |
| `n_studies_aggregated` | int |  | Number of studies included. |
| `n_datasets_or_spectra` | text |  | Datasets or spectra, for data resources. |
| `search_period` | text |  | Search period. |
| `pooled_performance` | text |  | Pooled accuracy as reported. |
| `risk_of_bias_tool` | text |  | Risk-of-bias tool. |
| `study_level_data_available` | text |  | Whether a per-study table is available. |
| `data_url` | url |  | Link to per-study data. |
| `registration` | text |  | PROSPERO or other registration. |
| `status` | text |  | Published, protocol, active resource, etc. |
| `access` | text |  | Open access, paywalled, etc. |
| `description` | text |  | What it is, in our own words. |
| `overlap_note` | text |  | How many of its studies are already in papers.csv. |
| `sources` | list |  | Other sources read. |
| `verified_from` | text |  | Full text, abstract, landing page or snippet. |
| `last_verified` | date |  | Date last checked. |
| `notes` | text |  | Notes. |
| `added` | date | yes | Date added. |

## Leads to screen (`data/leads.csv`)

Relevant-looking papers found during searches but not yet screened or extracted.

| Column | Type | Required | Description |
|---|---|---|---|
| `title` | text |  | Title or short citation (a title or a DOI/link is needed). |
| `doi_or_url` | text |  | DOI or link. |
| `why` | text |  | Why it may be relevant. |
| `search_area` | text |  | Where it was found. |
| `added` | date | yes | Date added. |

## Excluded records (`data/excluded.csv`)

Records removed after checking, with the reason.

| Column | Type | Required | Description |
|---|---|---|---|
| `title` | text | yes | Title. |
| `doi` | doi |  | DOI. |
| `reason` | text | yes | Reason excluded. |
| `added` | date | yes | Date excluded. |

## Vocabularies (`data/vocabularies.json`)

- **disease_category**: Infectious – viral; Infectious – bacterial/fungal; Infectious – parasitic; Sepsis/critical care; Cancer; Neurological; Psychiatric/neurodevelopmental; Metabolic/endocrine; Renal/urological; Hepatic/gastrointestinal; Cardiovascular; Autoimmune/rheumatic/musculoskeletal; Respiratory; Obstetric/gynaecological/reproductive; Hematological (non-malignant); Ocular; Oral/dental; Multi-condition/health screening; Other
- **biofluid**: Serum; Plasma; Whole blood; Dried blood spot; Blood cells; Saliva; Urine; CSF; Tears; Sweat; Sputum; BAL fluid; Swab (nasal/NP/OP); Gargle/mouthwash; Exhaled breath condensate; Synovial fluid; Pleural effusion; Ascites/peritoneal fluid; Bile; Amniotic fluid; Cervicovaginal fluid; Semen/seminal plasma; Follicular fluid; Breast milk; Gingival crevicular fluid; Ocular fluid; Extracellular vesicles
- **technique**: Raman; Resonance Raman; SERS; SRS; CARS; TERS; ATR-FTIR; Transmission FTIR; Transflection FTIR; HT-FTIR; FTIR microscopy/imaging; FTIR (mode NR); NIR; QCL-IR; O-PTIR; AFM-IR; Field-resolved IR; THz; Photoacoustic IR
- **technique_family**: Raman; IR; Raman+IR; Other
- **approach**: Label-free fingerprint; Targeted/labelled assay; Analyte quantification; Mixed
- **sample_state**: Dried; Liquid; Dried + liquid; NR
- **validation_type**: External cohort; Independent test set; Repeated random splits; k-fold CV; Leave-one-out CV; Leave-one-patient-out CV; None/training only; Unclear
- **classification_level**: Patient/sample-level; Spectrum-level; Unclear
- **data_availability**: Open; In article/SI only; On request; Not stated; Restricted
- **extraction_basis**: Full text; Abstract + partial full text; Abstract only
- **dataset_category**: Paper-linked clinical biofluid dataset; Other clinical/biomedical dataset; ML benchmark/collection; Reference spectral library/database; Band-assignment reference; Software with bundled datasets; Other-modality resource
- **review_type**: Review; Meta-analysis; Pre-analytical/standardisation; Protocol; Database/software paper; Technology/method paper; Perspective
- **status_group**: Planned or recruiting; Active, not recruiting; Completed; Unknown (not updated); Stopped early or withdrawn; Status not reported
- **spectroscopy_role**: Primary index test; Secondary or exploratory outcome
- **purpose**: Diagnosis; Screening/early detection; Prognosis/monitoring; Treatment response; Other
- **effort_type**: Company/product; Regulatory/HTA milestone; Funded research project; Consortium/network/society; Standardisation/reference materials; Cohort/biobank with spectroscopy; Health economics/implementation; Preprint (not peer reviewed); Other
- **resource_type**: Meta-analysis; Systematic review; Scoping review; Umbrella review; Bibliometric analysis; Tabulated narrative review; Registered review protocol; Dataset hub/benchmark; Spectral library; Literature database/knowledge base; Foundation-model corpus; Data standard/FAIR initiative
- **confidence**: High; Medium; Low

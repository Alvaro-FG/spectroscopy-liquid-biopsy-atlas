# Changelog

Add a dated entry at the top for every monthly update. The website shows the latest entries on the Methods page.
Format: a `## YYYY-MM-DD (version YYYY.MM)` heading followed by bullet points.

## 2026-12-19 (version 2026.12, fourth pass and full re-check)
- Added 77 published studies (P573-P649): 7 published since 9 December and 70 older studies found by searching other biofluids (cerebrospinal fluid, tears, sputum, swabs, extracellular vesicles, synovial fluid and others), pre-2020 serum SERS of cancer, and neurological, infectious, metabolic, renal, cardiovascular, autoimmune, psychiatric and obstetric conditions. All were extracted from abstracts only.
- Re-checked every study P001-P572 against its abstract (and, for 219 studies, the open full text) by blind re-extraction: 194 values were corrected in 109 studies, mostly the validation type, the classification level and headline figures taken from a secondary comparison; each correction is described in the study's spot_check field. 41 studies with no abstract available could not be re-checked.
- An independent check of 20 random corrections confirmed 18, found 2 unclear and none wrong; one of the unclear ones (P277) was reverted.
- No study in the atlas is retracted (Crossref and Europe PMC). Ten have a published correction and one a new version; their notes say so. Five pairs of studies that appear to report the same cohort are noted in each record.
- Added 24 reviews (R076-R099), 1 meta-analysis (A026), 9 leads and 25 documented exclusions. 14 older leads that are now included or excluded were removed from the leads list.
- Website: study pages and topic pages show participants, samples and spectra; page titles and descriptions are shorter, so search results show them in full; the study list and download pages describe the atlas as a dataset for Google Dataset Search; an llms.txt guide for AI assistants was added; and the date of the latest update now shows beside the site name on every page.
- Every page now says that the records were gathered and extracted with the help of AI tools and may contain errors, with an email address for reporting them. The maintainer is Álvaro Fernández-Galiana.
- The Overview page now shows the number of published studies per year by technique family (Raman, infrared, and both), in place of the illustrative spectrum; selecting a year opens that year's studies.

## 2026-12-10 (version 2026.12, participants, samples and spectra)
- Each study now records three counts: participants (distinct people), samples (specimens measured) and spectra, in place of the single cohort size. Where only participants are given, one sample per person is assumed and the counts_basis field says so; counts_note explains how each was derived. The counts were taken from the full text where it is open (194 studies) and from the abstract otherwise.
- The accuracy chart on the Published studies page can plot study size as participants, samples or spectra, and shows the points only, without median trend lines.

## 2026-12-09 (version 2026.12, third pass)
- Added 76 published studies (P497-P572): 18 published since 21 November and 58 older studies found by checking coverage of serum SERS of gastric, colorectal, oesophageal and nasopharyngeal cancer and of serum infrared spectroscopy of cancer. All were extracted from abstracts; two headline values were corrected after an automatic check against the abstracts.
- Added 8 reviews and methods papers (R068-R075), 1 systematic review (A025), 3 leads and 17 documented exclusions. Labelled SERS assays (nanotags, aptamers, CRISPR) were included only where the paper reports diagnostic performance in patients.

## 2026-11-21 (version 2026.11, second pass)
- Renamed the site to the Spectroscopic Liquid Biopsy Atlas and added a statement of its aims to the Overview page.
- Added a page for every published study and topic pages by biofluid, disease area, condition and technique, so that the records can be found by search engines and AI assistants.
- Added 154 published studies (P328-P481), mostly from 2025-2026, found by PubMed searches of Raman/SERS and infrared spectroscopy of blood, saliva, urine and other biofluids. They include the first field-resolved infrared study of a biofluid (Kepesidis 2025, 2,533 participants), a plasma infrared study of mortality risk in coronary artery disease with three external cohorts (von Scheidt 2026), and many new saliva and urine studies.
- All new records were extracted from abstracts only (extraction basis "Abstract only").
- Added 2 open datasets (D102 Lyme disease blood Raman, D103 cholangiocarcinoma serum SERS), 7 methods and pre-analytical papers (R061-R067), 1 meta-analysis (A024) and 1 UK study summary (T055, MICROSCREEN).
- Added 15 more studies (P482-P496) from a targeted search of other biofluids: nasal and nasopharyngeal swabs, sputum, bronchoalveolar lavage, tears, cerebrospinal fluid and synovial fluid. They include the first AFM-IR study of a clinical biofluid (tears in diabetes, Kondrakhova 2025).
- Added a licence and credit notice to the website, downloads and workbook: the CC BY 4.0 licence covers this compilation; papers and datasets stay with their authors, and no copies of other groups' data are hosted.
- Leads: 6 leads were resolved; 6 new leads were added for checking. About 85 older leads (mostly pre-2024 papers) remain for future updates.
- Spot check: 10 random new records were re-checked against their abstracts; all biofluid, technique, cohort and headline figures matched. Two records listed unspecified cross-validation as k-fold; both were corrected to "Unclear".

## 2026-11-09 (version 2026.11)
- First public release: 327 published studies (1995–2026), 54 registered studies, 37 ongoing efforts, 23 aggregating resources, 101 open datasets, spectral libraries and tools, and 60 reviews and methods papers.
- Five studies added while searching trial registries and company efforts, including the EMBRACE multicentre validation of a serum infrared brain-tumour test (P323).
- Independent spot checks of 40 published-study records and 24 records in the newer tables; all issues found were fixed.

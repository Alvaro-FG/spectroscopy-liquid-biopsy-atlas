# Monthly update protocol

This is how the database and website are kept current. A typical month takes two to four hours, most of it screening search results.
Everything you edit lives in `data/`; the website, downloads and data dictionary are rebuilt from it.

## The monthly routine at a glance

| Step | What you do | Command or file |
|---|---|---|
| 1 | Generate this month's checklist | `python scripts/checklist.py` → `checklists/YYYY-MM.md` |
| 2 | Run the saved searches for the window since the last update | Section 4 |
| 3 | Screen the hits against the inclusion rules | Section 3 |
| 4 | Add new records and edit changed ones | `data/*.csv`, rules in section 5 |
| 5 | Re-check open registered studies and stale efforts from the checklist | `data/registered_studies.csv`, `data/ongoing_efforts.csv` |
| 6 | Validate and fix every error | `python scripts/validate.py` |
| 7 | Set `last_updated` and write the changelog entry | `data/site.json`, `CHANGELOG.md` |
| 8 | Build, check and preview the site | `python scripts/build.py`, `python scripts/check_site.py`, then `python -m http.server -d docs 8000` |
| 9 | Commit and push, or open a pull request; GitHub publishes the site | Section 7 |

Every third update (for example February, May, August and November) also do the spot check in section 6.

## 1. One-time setup

1. **Repository and Pages.** Push this folder to a GitHub repository. In the repository go to *Settings → Pages* and set *Source* to **GitHub Actions**. The workflow in `.github/workflows/pages.yml` then validates, builds and publishes the site on every push to `main`.
2. **Site settings.** Edit `data/site.json`: `repository_url` (e.g. `https://github.com/your-name/spectroscopy-liquid-biopsy-atlas`), `site_url` (e.g. `https://your-name.github.io/spectroscopy-liquid-biopsy-atlas/`), `maintainers` (names shown in the citation on the website) and `contact` (the email address shown for error reports). The maintainer and author is Álvaro Fernández-Galiana; both fields and the author entry in `CITATION.cff` are already set. With `repository_url` set, the site also links to the GitHub error and suggestion forms. In `CITATION.cff`, remove the `# ` in front of `url:` and `repository-code:` and put in the same addresses.
3. **Local tools.** Install Python 3.10 or later, then run `pip install -r scripts/requirements.txt` in this folder. Check the setup with `python scripts/validate.py`.
4. **Alerts.** Turn the searches in section 4 into saved alerts so that each month starts from a short list:
   - PubMed: run the query in 4.1, then *Create alert*, monthly.
   - Europe PMC: run the query in 4.2 (it also covers medRxiv and bioRxiv preprints) and save it as an alert.
   - ClinicalTrials.gov: create an account, run the search in 4.3 and save it with email notifications.
   - Google Scholar and Google News alerts for "Raman blood test", "spectroscopic liquid biopsy", "infrared blood test cancer" and the company names in `ongoing_efforts.csv`.
5. **Search engines.** Once the site is live and `site_url` is set (step 2), the build adds canonical links, structured data and `sitemap.xml`. Then, once:
   - Google: open [Search Console](https://search.google.com/search-console), add the site as a *URL prefix* property (`https://your-name.github.io/spectroscopy-liquid-biopsy-atlas/`), verify it with the HTML-tag method (paste the tag's `content` value into `google_verification` in `data/site.json`, then build and push), and submit `sitemap.xml` under *Sitemaps*.
   - Bing (its index also feeds some AI search tools): open [Bing Webmaster Tools](https://www.bing.com/webmasters), choose *Import from Google Search Console*, or add the site and submit the sitemap.
   - Google Dataset Search: paste the home page address into the [Rich Results Test](https://search.google.com/test/rich-results); it should find one *Dataset*.
   - Zenodo: connect the repository (see section 7, step 6) and put the concept DOI in `doi` in `data/site.json`. The DOI makes the atlas citable and is added to the structured data.
   - Links: add the website to the GitHub repository's *About* box with the topics `raman-spectroscopy`, `infrared-spectroscopy`, `liquid-biopsy`, `biofluids`, `open-data`; link to it from your group pages and ORCID; and mention it in talks, papers and society newsletters. Links from other sites are what search engines and AI assistants weigh most.

## 2. Roles

- **Curator:** runs steps 1-9.
- **Reviewer:** reads the pull request and checks a few new records against their sources before merging. If there is only one person, wait a day and review your own changes with fresh eyes.

## 3. What to include

Include a record when **all** of these hold:
- the samples are a **human biofluid**: serum, plasma, whole blood, dried blood spots, blood cells, saliva, urine, CSF, tears, sputum or lavage, swabs, synovial fluid, effusions, bile, amniotic, cervicovaginal or seminal fluid, or extracellular vesicles isolated from these;
- the measurement is **vibrational spectroscopy**: Raman, resonance Raman, SERS, SRS/CARS, ATR, transmission or high-throughput FTIR, NIR, QCL-IR, O-PTIR, AFM-IR or field-resolved IR;
- the aim is to **detect, diagnose, screen for, stage, monitor or predict** a disease or condition in people (patients or cohorts, not spiked samples).

Exclude: tissue and biopsies (including in vivo probes), measurements through the skin, cell lines, animal studies, exhaled breath, cultured microbial isolates, purely analytical studies on spiked samples, and non-vibrational methods (NMR, mass spectrometry, fluorescence on its own). On registries, "near-infrared spectroscopy" usually means cerebral or muscle oximetry or fNIRS brain imaging; those are out of scope.

Special cases:
- **Preprints** go into `ongoing_efforts.csv` as *Preprint (not peer reviewed)*. When the paper is published, add it to `papers.csv` and update the preprint record's `stage_or_status` to "Published as P###".
- **Conference abstracts** without full results go into `leads.csv`.
- **The same cohort in several papers:** one row per paper; say so in `notes`.
- **Borderline records** (for example swab-collected cells): include only with a note explaining why, or put them in `excluded.csv` with the reason.
- Records you screen out after reading the full text go into `excluded.csv` with a one-line reason, so nobody screens them again.

## 4. Searches

Run each search for the period since the date in `data/site.json` → `last_updated` (the checklist shows the window).

### 4.1 PubMed
```
(("Spectrum Analysis, Raman"[MeSH] OR raman[tiab] OR "surface-enhanced raman"[tiab] OR "surface enhanced raman"[tiab]
  OR SERS[tiab] OR "Spectroscopy, Fourier Transform Infrared"[MeSH] OR FTIR[tiab] OR "ATR-FTIR"[tiab]
  OR "infrared spectroscopy"[tiab] OR "mid-infrared"[tiab] OR "near-infrared spectroscopy"[tiab]
  OR "vibrational spectroscopy"[tiab] OR "molecular fingerprinting"[tiab])
AND (serum[tiab] OR plasma[tiab] OR blood[tiab] OR saliva*[tiab] OR urine[tiab] OR urinary[tiab]
  OR "cerebrospinal fluid"[tiab] OR tear*[tiab] OR sputum[tiab] OR "synovial fluid"[tiab] OR exosome*[tiab]
  OR "extracellular vesicle*"[tiab] OR biofluid*[tiab] OR "body fluid*"[tiab] OR "liquid biopsy"[tiab]
  OR "dried blood spot*"[tiab])
AND (diagnos*[tiab] OR detect*[tiab] OR screen*[tiab] OR classif*[tiab] OR discriminat*[tiab] OR monitor*[tiab]
  OR prognos*[tiab])
NOT (oximetry[tiab] OR "cerebral oxygenation"[tiab] OR fNIRS[tiab] OR "tissue oxygen*"[tiab]))
NOT (animals[mh] NOT humans[mh])
```
Add a date limit such as `AND ("2026/11/09"[EDAT] : "3000"[EDAT])` with the last update date.

### 4.2 Europe PMC (journal articles and preprints)
```
(raman OR "surface-enhanced raman" OR SERS OR FTIR OR "ATR-FTIR" OR "infrared spectroscopy" OR "vibrational spectroscopy")
AND (serum OR plasma OR saliva OR urine OR "cerebrospinal fluid" OR exosome OR "extracellular vesicles" OR "liquid biopsy" OR biofluid)
AND (diagnosis OR detection OR screening OR classification)
AND FIRST_PDATE:[2026-11-09 TO 2026-12-31]
```
Add `AND SRC:PPR` to see only preprints.

### 4.3 Trial registries
- **ClinicalTrials.gov:** *Other terms* = `Raman OR SERS OR "surface-enhanced Raman" OR "infrared spectroscopy" OR FTIR OR "spectroscopic liquid biopsy" OR "molecular fingerprinting"`, filtered by *First posted* since the last update. Discard oximetry and fNIRS studies.
- **ISRCTN** (isrctn.com): searches for `Raman`, `infrared spectroscopy`, `FTIR`, `spectroscopy blood test`.
- **ChiCTR** (chictr.org.cn): `拉曼` (Raman), `表面增强拉曼` (SERS), `红外光谱` (infrared spectroscopy), and the English terms.
- **WHO ICTRP** (trialsearch.who.int): `Raman OR "infrared spectroscopy" OR FTIR`; this also covers ANZCTR, CTRI, DRKS, jRCT and others.
- **UK HRA research summaries** (hra.nhs.uk): `Raman`, `spectroscopy`, `liquid biopsy`.

### 4.4 Ongoing efforts
- Company news and regulatory decisions: the alerts from setup step 4; the FDA device databases (510(k), De Novo, Breakthrough Devices) and NICE for "Raman", "infrared" and "spectroscop".
- Funders: CORDIS (`Raman liquid biopsy`, `infrared spectroscopy blood`), UKRI Gateway to Research, NIHR Funding and Awards, NIH RePORTER (`"surface-enhanced Raman" AND serum`).
- Networks and standards: CLIRSPEC news, the SPEC conference, COST Action CA25149, VAMAS TWA 42.

### 4.5 Open data and evidence syntheses
- Zenodo, Figshare, Kaggle and Hugging Face: `Raman serum`, `FTIR plasma`, `SERS urine`, `infrared saliva`.
- New meta-analyses and systematic reviews: the PubMed query from 4.1 with `AND (meta-analysis[pt] OR systematic[sb])`.
- PROSPERO (crd.york.ac.uk/prospero): `Raman`, `infrared spectroscopy`, `vibrational spectroscopy`.

Keep a short note of what each search returned. This can go in the pull request description or at the end of the month's checklist.

## 5. Entering records

**Editing the files.** The CSV files open in Excel, LibreOffice or Google Sheets. Save as *CSV UTF-8*. Excel can silently change dates such as `2026-05` into `May-26`; LibreOffice or the GitHub web editor avoids this, and `validate.py` catches it. Column definitions are in `DATA_DICTIONARY.md`.

**General rules**
- **IDs:** use the next free ID printed by `validate.py` (`P328`, `T055`...). Never reuse or renumber an ID: other files and links refer to them.
- **Several values in one cell** are separated by `; ` (semicolon and space), e.g. `Serum; Plasma`.
- **Controlled columns** must use a value from `data/vocabularies.json`. In multi-value columns (biofluid, technique) anything new is written `Other: description`. If a new value keeps recurring, add it to the vocabulary.
- **Not reported:** write `NR` in text and vocabulary columns; leave numeric cells blank.
- **Numbers:** sensitivity, specificity and accuracy as percentages 0-100; AUC 0-1; counts as whole numbers.
- **Participants, samples and spectra:** record the three separately. `n_participants` is distinct people, all groups combined; `n_samples` is specimens measured (repeat collections from one person count separately, technical replicates do not); `n_spectra` is the total number of spectra analysed (multiply when the paper gives samples and spectra per sample). If only participants are given, enter the same number as samples and say "assumed one sample per person" in `counts_basis`. Leave a count blank rather than guess, and explain any derivation in `counts_note`.
- **Dates:** `YYYY-MM-DD` (or `YYYY-MM`, `YYYY`). DOIs without `https://doi.org/`. Links start with `https://`.
- **added:** the date of this update, so the site can show what is new.
- **Summaries and notes in your own words.** Do not paste abstract text.
- **The AI disclaimer stays.** Every page says that the records were gathered with the help of AI tools and may contain errors, with a way to report them (`ai_notice` in `scripts/build_pages.py`). Keep it, and keep `contact` in `data/site.json` up to date.

**Published studies (`papers.csv`)**
- One row per paper. The headline sensitivity, specificity, accuracy and AUC are for the main comparison, taken from the most independent evaluation the paper reports: external cohort, then independent test set, then cross-validation. Put everything else in `performance_summary`.
- `validation_type` is the strongest validation reported; `classification_level` says whether results were per patient/sample or per spectrum (or `Unclear`).
- `extraction_basis` is `Abstract only` when the full text was not available. Paywalled papers are fine to include on that basis.
- If the paper shares its spectra, add the dataset to `datasets.csv` and link both ways (`linked_datasets` in the paper, `paper_id` in the dataset).

**Registered studies (`registered_studies.csv`)**
- Copy `status` as the registry words it. `status_group` can be left blank; the build fills it in.
- Always update `last_checked` when you look at a record, even if nothing changed.
- When results are published, add the paper to `papers.csv` and its ID to `db_paper_ids`. Note in `notes` whether the link is stated in the registry or paper, or is a probable match.
- Ethics-approval summaries and institutional listings may be added, with a `registry` name that ends in "(not a trial registry)".

**Ongoing efforts (`ongoing_efforts.csv`)**
- Report company statements as claims ("the company reports ...") unless a regulator or funder confirms them, and set `confidence` accordingly: High for a primary source, Medium for a reputable secondary source, Low for indirect evidence.
- Update `stage_or_status` and `last_verified` whenever you check a record.

**Aggregating resources (`aggregating_resources.csv`)**
- Record pooled figures exactly as reported, with confidence intervals. If a per-study table is open, note in `overlap_note` how many of its studies are already in `papers.csv`, and add the missing ones to `leads.csv`.

## 6. Checks before publishing

1. `python scripts/validate.py` must report **0 errors**. Read the warnings too.
2. **Spot check, every third update.** Section 6 of the month's checklist lists ten random records. Check each against its source. Fix what is wrong, write the result in `spot_check` (papers) or `notes`, and add a dated sentence to `quality_notes` in `data/site.json`, e.g. "February 2027: 10 records re-checked, 9 correct, 1 minor issue fixed."

## 7. Publishing

1. Set `last_updated` in `data/site.json` to today's date. It is the "Last updated" date shown beside the site name on every page, and the version shown on the site, in the downloads and in `CITATION.cff` (e.g. 2026.12) comes from it.
2. Add an entry at the top of `CHANGELOG.md`:
   ```
   ## 2026-12-07 (version 2026.12)
   - Added 9 published studies (P328-P336), 3 registered studies (T055-T057) and 2 efforts (E038-E039).
   - Updated the status of 6 registered studies; T008 now links to its results paper (P331).
   ```
   `validate.py` prints the change in each table since the last build, to help with the counts.
3. Run `python scripts/build.py` and `python scripts/check_site.py` (it lists any broken links), then `python -m http.server -d docs 8000` and open http://localhost:8000. Find two or three of the new records with the search box and open their details, and check that the new date shows beside the site name at the top of every page.
4. Commit and push:
   ```
   git add -A
   git commit -m "Monthly update 2026-12"
   git push
   ```
   Or push to a branch and open a pull request: the *Validate data* workflow checks it, and a reviewer merges it.
5. Open the *Actions* tab on GitHub. The *Build and deploy site* run takes about a minute. If it fails, its log lists the file, row and problem, and the published site stays as it was.
6. Optional: make a release so that this version gets its own DOI. On GitHub, open *Releases → Draft a new release*, type a new tag such as `v2027.01`, give it a title such as "Version 2027.01" and choose *Publish release*. If the repository is connected to Zenodo, Zenodo archives the release within a few minutes and gives it a DOI; the concept DOI in `data/site.json` always points to the latest version.

## 8. Changing the structure

- **New vocabulary value:** add it to `data/vocabularies.json`.
- **New column:** add it to `scripts/schema.py` and to the CSV header row. The data dictionary, downloads and validation update automatically; to show it on the website, add it to the table or details list in the matching file in `docs/assets/`.
- **Site title, tagline or description:** `data/site.json`. The build writes them into every page's header, title and metadata. Then run `python scripts/make_social_card.py` to redraw the image shown when a link is shared.
- **Page titles and descriptions for search engines:** `PAGES` near the top of `scripts/build_pages.py`. Text between `<!-- gen:... -->` markers in `docs/*.html` is rewritten by every build; edit the text around the markers freely.
- **Topic pages** (`docs/browse/`): the biofluid groups, disease areas, condition keywords and techniques are lists near the top of `scripts/build_pages.py`. Add a condition there (a name and a keyword pattern) and the page appears once it has six studies.
- **Look and feel:** colours and type are CSS variables at the top of `docs/assets/style.css`. The chart colours (`--s1` to `--s5`) were checked for colour-blind safety; change them together.

## 9. Troubleshooting

- **"The data could not be loaded"** when opening `docs/index.html` by double-clicking: browsers block local data files. Use `python -m http.server -d docs 8000` instead.
- **Validation error about a vocabulary value:** check the spelling against `data/vocabularies.json`, or use `Other: ...` in multi-value columns.
- **Dates changed after saving in Excel:** retype them as text (`'2026-05`) or use LibreOffice.
- **The Action succeeded but the site did not change:** wait a minute and reload without the cache (Shift + reload).

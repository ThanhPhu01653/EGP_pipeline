# EGP Pipeline — Winning-Bid Price Warehouse for Medical Equipment & Supplies

A data warehouse of winning-bid prices for medical equipment and supplies from Vietnam's national e-procurement portal, built to help hospitals look up reference prices when preparing tenders.

## Problem

Winning-bid results are public, but the fields that identify a product — manufacturer, model, unit of measure, country of origin — are free text typed by hundreds of different buyers. The same product appears under many spellings, so prices cannot be compared directly. This project turns about 1 million raw line items into a normalized, queryable star schema where "the same product" is defined by an explicit, tested rule: `manufacturer | model | comparison unit`.

## Architecture

```mermaid
flowchart LR
    A[EGP portal API] --> B[Incremental crawler<br/>date chunks + checkpoint]
    B --> C[Bronze<br/>JSONL, raw]
    C --> D[Silver<br/>Parquet: units, origin,<br/>manufacturer / product identity]
    D --> E[Gold<br/>PostgreSQL star schema]
    E --> F[Power BI report<br/>price lookup]
```

| Layer | Content | Status |
|---|---|---|
| Bronze | Raw API rows, one JSONL file per ~8-day chunk (190 files, 1,041,138 rows, published through 2026-12-11) | Crawled by the scheduled run of 13/12/2026 (the final data cut-off for the report). Silver and Gold were both rebuilt from it |
| Silver | Cleaned, typed, normalized rows with identity and product-group columns | Done, closed (run `20261213_022504_307584`) |
| Gold | PostgreSQL star schema: 1 fact table + 9 dimension tables | Loaded 13/12/2026 (full reload, `passed_swapped`, 46/46 reconciliation checks) |
| Price flags | `price_flag` per fact row (`none`, `price_outlier`, `suspected_total`, `no_group`, `not_evaluated`) and a price-lookup view `v_tra_cuu_gia` | Loaded (`sql/gold/02_tang3.sql`, 13/12/2026): 480,344 `none`, 764 `price_outlier`, 69 `suspected_total`, 197,260 `no_group`, 362,701 `not_evaluated` |
| Power BI report | Price lookup and market overview, 5 pages, imports the Gold schema (`powerbi/`) | Built |
| Tender-pricing page | Price-lookup page for tenders | Planned |

## Key numbers

Final data cut-off of the report: Silver run `20261213_022504_307584` (scheduled run of 13/12/2026, data through 2026-12-11) and the Gold load of the same run (`reports/gold_load/reconcile_20261213_023011.json`, mode `full`, status `passed_swapped`, 46/46 checks passed). Source of figures: `docs/report_facts.md` and `reports/chot_1312/moc_1312.md`; changes against the 28/11 figures: `reports/chot_1312/doi_so_voi_2811.md`.

| Metric | Value | Definition |
|---|---|---|
| Silver rows | 1,041,138 | One row = one line item of one winning-bid result |
| Data period | 2023-01-31 → 2026-12-11 | By `published_date` (date the result was published); 2026 is a partial year |
| Buying organizations | 1,912 | Distinct `buyer_code` in Silver |
| Manufacturer spellings → keys | 44,902 → 20,318 | Distinct cleaned manufacturer strings → normalized manufacturer keys (status `accepted`) |
| Unit coverage | 98.04% | Rows whose unit was accepted, mapped, parsed from a package description, or auto-corrected |
| Origin coverage | 81.90% | Rows with a standardized country of origin (including origins inferred from the text when only one candidate is present) |
| Identified rows | 679,255 (65.24%) | Rows with accepted manufacturer + model present + standardized unit |
| `comparison_key` values | 214,214 | Distinct `manufacturer \| model \| unit` keys among identified rows |
| Rows in keys with ≥ 10 rows | 46.75% | Share of identified rows that fall in a key with at least 10 rows (comparable with many others) |
| Merge accuracy (100-row manual sample) | Units 40/40; manufacturers 55/58 judged rows, est. ~98.8% overall (approx. 94–100%) | Owner-graded sample; 7 rows got supplementary grading notes from an AI assistant, reviewed and approved by the owner; 2 rows unsure. `reports/accuracy_sample_identity_v2/accuracy_result.md` |
| Gold fact rows | 1,041,138 | Rows in `gold.fact_trung_thau`, equal to the Silver rows of the 13/12 run |
| Gold dimension tables | 9 | Time, buyer, product, manufacturer, product group, product type, origin, contractor, province |

Coverage is not accuracy. These figures show how much data was normalized, not that every normalization is correct. A manual sample review of an earlier Silver run (before the identity fixes of 12–15 Nov, not repeated since) found manufacturer correct in 57/60 rows (95.0%), unit 60/60, origin 58/58 (`reports/accuracy_sample_v1/`).

## Power BI report

`powerbi/EGP_TraCuuGia.pbip` is a Power BI project (TMDL model, PBIR report) that imports the Gold schema from PostgreSQL. Its interface is in Vietnamese. Prices are always shown per base unit, with different units never mixed in one median.

| Page | What it answers |
|---|---|
| Price by product type | Search a product type; number of winning bids, P25 / median / P75, comparison by manufacturer and by origin group, quarterly trend, price against purchase quantity |
| Search by product | Search by product name (with or without Vietnamese accents), manufacturer or model; product list, monthly price, top contractors, individual winning bids |
| Product-type detail (hidden) | Drill-through target from the first page: the products behind one product type and unit |
| Overview | Number of winning bids, buyers, contractors and identified products; share by product group; supplier concentration (HHI); price dispersion; price by origin group |
| Data quality and method | Data date, pipeline run history, distribution of price flags |

Business thresholds (time windows, minimum number of rows and so on) are parameters defined once in the model. `powerbi/tools/` checks the report: figures against independent SQL, search boxes against SQL `ILIKE`, and page layout.

## Engineering highlights

- **Incremental crawl.** The crawler works in date chunks, writes each chunk to a `.tmp` file, checks the row count against the API total, and only then replaces the final file and updates the checkpoint. The last chunks are always re-crawled to catch late-published results.
- **Exact prices.** Prices and quantities are held as `Decimal` (38,15) in Silver; the quantity × price product in Gold is computed as PostgreSQL `numeric`.
- **Rules as data.** Unit, origin, identity and product-group rules live in JSON files under `config/`, separate from the code that applies them.
- **Conservative manufacturer merging.** Manufacturer aliases are approved lists, grouped into clusters with Union-Find. Principle: *when unsure, don't merge*. Subcontracted products ("made by A for B") are kept separate from both A and B.
- **Safe Gold reload.** A full load builds `gold_staging`, runs reconciliation checks against Silver (46 in the 13/12 load), and only then swaps it in as `gold` inside a single transaction. A failed check leaves the old `gold` untouched.
- **Invariants checked on the whole dataset.** For example, every `comparison_key` must have exactly one manufacturer, model, comparison unit and base unit; the loader stops and prints examples if not. (Run on all Silver files, even in `--sample` mode.)
- **Measured decisions.** Every normalization decision has a measuring script and report under `reports/`.
- **Tests.** `unittest` tests cover normalization rules, identity merging, the Silver closing step and the Gold loader.

## Key design decisions

| Decision | Why | Evidence |
|---|---|---|
| Never merge manufacturers on fuzzy similarity alone | Fuzzy matches look right but are often different companies | In a manual review of 228 suggested pairs, 161 became merges, 46 were already merged by rules, 21 were rejected; typical false suggestions: vital ~ ideal healthcare, asanus ~ signus |
| `comparison_key` = manufacturer + model + unit; origin is not in the key | Adding origin would shrink the set of comparable rows; factories in other countries usually already differ by name | Origin coverage is ~81%; decision recorded in `docs/project_context.md` |
| Use only `donGia` as the price | The alternative field is a duplicate | `donGiaDuThau` exists in 396,934 rows and equals `donGia` in 100% of them |
| Do not treat ml/litre or g/kg as the same unit | They differ by a factor of 1,000, not by spelling | Median price ratio 0.0010 across 845 (ml/litre) and 95 (g/kg) groups |
| Full reload of Gold on every run, no incremental load | Silver is rebuilt in full, and planned price flags depend on whole-group medians | Full load of 1,001,706 rows took 153 s including tier 3 (peak RAM about 1 GB) |
| No bridge table for contractors and provinces | Almost every row has a single contractor and a single province | 100% of rows have exactly one contractor code; only 844 rows (0.08%) span 2+ provinces |

Details: `docs/data_rules.md`, `docs/gold_design.md`.

## Development approach

Built with an AI coding assistant running in an isolated Docker sandbox. Problem framing, design decisions, manual review of normalization rules and merge clusters, validation gates and reproducibility checks are by the author. Examples: the author gave an explicit verdict on each of 363 proposed manufacturer-merge clusters (326 merge, 27 drop-name, 10 split), though most merge verdicts were approved in batches based on suggestions rather than cluster by cluster. Before applying the identity fixes, stop conditions were fixed in advance (for example: stop if fewer than 45% of identified rows land in keys with ≥ 10 rows) and the simulation was checked against them. Reproducibility was checked at aggregate level: a Silver rebuilt on Windows reproduced the Linux-sandbox run's invariants exactly (1,001,706 rows; 642,858 identified; 206,205 comparison keys; 46.08% of rows in keys with ≥ 10 rows; 289 keys with ≥ 100 rows). The two runs were not compared row by row (the earlier sandbox run was overwritten), and that Windows run still had a `base_unit` defect (1,754 comparison keys with two base units), which was fixed afterwards.

## Repository structure

```
config/        Normalization rules (JSON), reference tables, crawler state
docs/          Data rules, Gold design, setup notes, progress log (in Vietnamese)
powerbi/       Power BI project (semantic model, report) and its check scripts
reports/       Measuring scripts and reports behind each decision; Gold load reconciliation
sql/gold/      Star-schema DDL
src/           Crawlers, Silver pipeline, normalization package, Gold loader
tests/         Unit tests
```

## Getting started

Windows / PowerShell. Developed with Python 3.13.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env        # then fill in the PostgreSQL settings (never commit .env)
```

Run each layer from the repository root:

```powershell
python src\equipments_crawl.py      # Bronze: crawl range set by CRAWL_START in the script; resumes from the checkpoint
python src\equipments_silver.py     # Silver: processes every chunk listed in the checkpoint
python src\gold_load.py --sample 5  # Gold: dry run on 5 evenly spread files, no swap
python src\gold_load.py             # Gold: full reload and swap into schema `gold`
python src\run_pipeline.py --dry-run  # weekly chain crawl -> Silver -> Gold -> etl.etl_run_log: prints the commands only (see docs/gold_setup.md section 3c)
```

Notes:
- Bronze data is not distributed (`data/` is not committed), so the Silver and Gold steps need your own crawl. The portal's availability is outside this project's control, and crawling is currently paused.
- Gold needs a PostgreSQL server, a database and a role; see `docs/gold_setup.md` (Vietnamese). `gold_load.py --help` lists all options (`--memory-limit`, `--threads`, `--no-swap`, ...).
- `config/*_checkpoint.json` files record absolute paths of the author's machine. The crawler stops with an error if a checkpoint path does not match its own `data/` folder, so start from an empty checkpoint on a new machine.

## Tests

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests
```

The full test suite passes at the v1.0 tag. Tests that need local data that is not distributed (Bronze files, the crawler checkpoint, an example quote file) are skipped with the reason printed.

## Status and roadmap

- Done: Bronze crawl (to 2026-12-11), Silver and Gold built from it by the scheduled run of 13/12/2026 (the final data cut-off of the report); Gold reconciled 46/46 checks.
- Done: price-quality flags (outliers, suspected total-instead-of-unit-price) and the price-lookup view `v_tra_cuu_gia` (214,214 products), loaded with the Gold load of 13/12.
- Loaded in the Gold load of 13/12: a product-type layer ("loại hàng", v7 with the packaging-unit rule for the price-mismatch check) built from product families + attribute axes (`config/loai_hang_*.csv`, `src/loai_hang.py`): 172 product types with products, assigned to 24,103 products / 121,496 identified rows (17.89% of identified rows); `dim_loai_hang`, display names v2 (display / search forms, NFC-normalized), the 9 product groups of Appendix 01 with their official names (`config/nhom_phu_luc_ten.csv`), origin groups (reference only) and the views `v_tra_cuu_loai_hang` / `v_gia_theo_nhom_nuoc`; `reports/tra_danh_muc/check_quotes.py` checks a quote file against them. Rules not yet reviewed by the owner (AI-graded samples only).
- Done: Power BI report (5 pages). Not yet refreshed on the 13/12 Gold or switched to the new display/search columns (`docs/powerbi_guide.md`, section "Việc cho Power BI").
- Next: tender-pricing lookup page, scheduled weekly refresh; the group-dispersion flag (`nhom_phan_tan`) is not built yet (threshold undecided).
- Validated on a small sample only: a manual review of 100 rows after the 12–15 Nov fixes found unit merging correct in 40/40 (95% CI 91–100%) and manufacturer merging correct in 55 of 58 judged rows (3 wrong, all from one cluster of two different legal entities with similar names; 2 unsure). Estimated population accuracy for manufacturer merging is about 99% (approximate interval 94–100%). The sample is small. Method: owner-graded; an AI assistant added grading notes on 7 rows the owner had left unsure, and the owner approved them. See `reports/accuracy_sample_identity_v2/accuracy_result.md`.
- Target completion: December 2026.

## Data source

Public winning-bid data from the national e-procurement portal, [muasamcong.mof.gov.vn](https://muasamcong.mof.gov.vn). This repository does not redistribute the data; `data/` is not committed.

## Documentation

Detailed documentation is in Vietnamese:
- [docs/data_rules.md](docs/data_rules.md) — normalization and identity rules, source limitations
- [docs/gold_design.md](docs/gold_design.md) — star schema, analysis questions, design decisions

# Archive — 2026-10-19 session log (historical detail)

Preserved from docs/progress.md reconciliation on 2026-10-19. Container clock is UTC;
Vietnam time = UTC+7 unless noted. Distinguish: **[verified-this-session]** vs **[earlier-session report — not reverified]**.

## Environment setup (19/10, earlier session)
- Docker container `1f43accf9340` (Linux WSL2, /.dockerenv present). Python `/project/.venv-docker/bin/python`
  (3.13.16, sys.prefix /project/.venv-docker). Dependencies installed from requirements.txt:
  pandas 3.0.6, numpy 2.5.3, requests 2.34.2, pyarrow 26.0.0; `pip check` clean. **[verified-this-session]**
- `requirements.txt` was UTF-16LE with BOM; converted to UTF-8 with identical package list
  (certifi 2026.7.22, charset-normalizer 3.5.1, idna 3.20, numpy 2.5.3, pandas 3.0.6,
  python-dateutil 2.9.0.post0, requests 2.34.2, six 1.17.0, tzdata 2026.4, urllib3 2.8.0, pyarrow 26.0.0). **[verified-this-session]**
- `.gitignore`: added `.venv-docker/` (existing entries preserved). **[verified-this-session]**
- Parquet round-trip smoke test passed (Vietnamese text, null, date32, decimal128(10,2)); temp file cleaned. **[verified-this-session]**
- A mid-session incident: Docker backend degraded ("Docker executable not found") and later a
  container recreation briefly removed the /project mount; user restored it. Marker of that era:
  `RESUME-MARKER-2026-10-19-1315-DKR-RESUMED` in reports/environment_check.txt. **[verified-this-session]**

## Model-normalization fix (19/10, earlier session)
- Owner-approved rules: model_raw preserves source value; model preserves case, punctuation,
  leading zeros, internal whitespace; NFC + outer trim allowed; null/empty → None; REQUIRED_TEXT unchanged.
- Implementation: `clean_text_preserve()` (src/equipments_silver.py lines 153–162) and branch
  `target == 'model'` in `normalize_equipment_text()` (lines 251–254). **[verified-this-session, re-verified 18:29 UTC]**
- Synthetic regression passed: `AB-CD-01`, `00123-A`, `  ABC  DEF / GHI  ` → `ABC  DEF / GHI`,
  `MODELL/01.2`, None/''/'   ' → None; model_raw unchanged. **[verified-this-session]**
- Bounded real sample: 62 records from
  `data/bronze/equipments/year_2023/month_3/equipments_2023-03-09_2023-03-16.jsonl` (62 lines total);
  transformation via existing functions; Parquet written+read back, schema verified.
  That chunk contains NO `kyMaHieu` values (dataset characteristic), so real-data model evidence
  is synthetic-only. Buyer_name real before/after examples in the summary. Report:
  `reports/model_validation/{validate_model_fix.py, model_validation_sample.parquet, validation_summary.txt}`. **[verified-this-session]**
- Note: `lowercase=False` alone would NOT have been sufficient (clean_text also collapses
  internal whitespace) — hence the separate preserve function.

## Handover reconciliation (19/10 late, documentation-only task)
- Merged owner handover into docs; original stored at `docs/handover_2026-10-19.md`. **[verified-this-session]**
- `config/origin_rules.json` (saved 18/10 21:56 +07): `tq→trung quốc` alias present; `tq` in
  restricted_names AND short_code_names (blocks `tq123`), removed from review_values;
  organization_markers (công ty, co., co., ltd., gmbh, ...); decision ids include country_first,
  manufacturer_country_suffix (v2), organization_country_tail; typo 0.85 / margin 0.10 / ≥6 chars / ≤4 words.
  Re-verified 18:29 UTC. **[verified-this-session]**
- Isolated origin checks (7 handover examples, via origins.normalize_origin, no pipeline):
  tq123→unmapped; `acon biotech (hangzhou) co., ltd. trung quốc`→extracted_single/organization_tail_v1;
  same with `tq` suffix; `germany, roche diagnostics gmbh`→country_first_v1;
  `công ty cổ phần nhựa y tế việt nam/ việt nam`→manufacturer_suffix_v2;
  `đức hoặc trung quốc`→needs_review; `máy chính: nhật bản / phụ kiện: trung quốc`→scoped_origin. **[verified-this-session]**
- Silver run history from logs (12 silver logs, 18/10):
  - 16:14 +07 run (log `equipments_silver_20261018_161451_393702.log`): unit totals accepted
    969,339 / mapped 9,366 / auto_corrected 22 / unmapped 20,766 / needs_review 1,641 / missing 453 /
    invalid 119 (≈97.71% — the figure cited in the handover); packaging parsed 2,359 /
    not_parsed 997,134 / skipped 1,760 / missing 453. **[verified from log]**
  - 22:11–22:14 +07 run (log `equipments_silver_20261018_221132_708524.log`): "Hoàn thành: 183 file,
    1.001.706 dòng"; origin standardized 774,425/1,001,706 = 77.3106%; origin status accepted
    588,570 / mapped 73,438 / auto_corrected 1,062 / extracted_single 111,355 / multiple 19,932 /
    scoped 5,345 / needs_review 185,016 / unmapped 16,647 / missing 341; unit totals mapped 9,057 /
    auto_corrected 54 / unmapped 21,043 (≈97.67% — units_rules.json was tweaked 21:39 +07).
    CSV export: exactly 10,000 rows. **[verified from log]**
- `reports/profiling/`: `origin_rule_report_summary.json` (21:59 +07; extracted_single 110,911 /
  needs_review 176,081 / unmapped 30,398 / multiple 15,719) vs `_before.json` (18:47 +07;
  extracted_single 102,086 / needs_review 183,849 / unmapped 31,886 — this matches the handover's
  76.3780% table). The 21:59 vs 22:11 divergence is unresolved (see progress.md).
- `equipments.csv` (17.7 MB, mtime 18/10 15:14 UTC = 22:14 +07): 10,000 rows, run_id
  20261018_221132_708524, `model_raw='VCS22421' → model='vcs22421'` (and OSR6111, OSR6107) —
  outputs predate the model fix. Re-verified 18:29 UTC. **[verified-this-session]**
- Checkpoint `config/equipments_checkpoint.json`: 183 chunks (176 non-zero), Windows `D:\...` paths.
  On POSIX these resolve to `/project/D:\...` (nonexistent) although files exist under
  `data/bronze/equipments/...` — full pipeline cannot run in Docker until path handling is decided. **[verified-this-session]**
- `reports/silver/` per-run JSON reports (referenced by log lines) are NOT present in the container;
  `reports/profiling/` files are. Evidence source for run summaries = logs, until reconciled
  with the Windows side. **[verified-this-session]**
- Bronze chunks sampled in the container (`year_2023/month_3/equipments_2023-03-09_2023-03-16.jsonl`)
  contain no `kyMaHieu`; the Windows-side full dataset does (CSV samples show models). **[verified-this-session for the sample; full-dataset claim reported]**
- `equipments_sample.csv` (10,000-row sample emailed 18/10, per handover) is NOT in the repo. **[not found]**

## Not done (per instructions, all sessions)
- No crawler runs; no full pipeline execution; no dataset modifications; no package installs;
  no changes to units/origin rules or REQUIRED_TEXT; Windows .venv untouched.

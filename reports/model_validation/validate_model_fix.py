#!/usr/bin/env python
"""Bounded validation using actual transformation functions."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import sys, json, os
from pathlib import Path
import pyarrow as pa, pyarrow.parquet as pq
from equipments_silver import (
    map_equipment_record, normalize_equipment_text,
    normalize_equipment_numbers, normalize_equipment_dates,
    cached_unit_fields, cached_origin_fields,
    clean_text_preserve,
)
import equipment_normalization.units as un
import equipment_normalization.origins as on
un.load_rules(); on.load_rules()

SOURCE = project_root() / "data/bronze/equipments/year_2023/month_3/equipments_2023-03-09_2023-03-16.jsonl"
OUT_DIR = project_root() / "reports/model_validation"
OUT_DIR.mkdir(parents=True, exist_ok=True)

samples = []
count = 0
with SOURCE.open('r', encoding='utf-8-sig') as f:
    for line in f:
        count += 1
        if count > 1000:
            break
        line = line.strip()
        if line:
            row = json.loads(line, parse_float=float)
            samples.append((count, row))

print(f"Source: {SOURCE} | Total lines in file: {sum(1 for _ in SOURCE.open('r', encoding='utf-8-sig'))} | Sampled: {len(samples)}")

before_after = []
for source_line, row in samples:
    rec = map_equipment_record(row, SOURCE, source_line)
    rec, issues = normalize_equipment_text(rec)
    rec, i2 = normalize_equipment_numbers(rec)
    rec, i3 = normalize_equipment_dates(rec)
    rec.update(cached_unit_fields(rec.get('unit_raw')))
    origin = rec.get('origin_raw')
    rec.update(cached_origin_fields(origin) if isinstance(origin, str) else cached_origin_fields(origin))
    before_after.append({
        'line': source_line,
        'raw_model': row.get('kyMaHieu'),
        'norm_model': rec.get('model'),
        'raw_name': row.get('tenCdtBmt'),
        'norm_name': rec.get('buyer_name'),
        'issues': len(issues),
    })

# Write parquet
schema = pa.schema([
    ('line', pa.int64()), ('raw_model', pa.string()), ('norm_model', pa.string()),
    ('raw_name', pa.string()), ('norm_name', pa.string()), ('issues', pa.int32()),
])
records = [{
    'line': b['line'], 'raw_model': str(b['raw_model']) if b['raw_model'] is not None else None,
    'norm_model': b['norm_model'], 'raw_name': str(b['raw_name']) if b['raw_name'] is not None else None,
    'norm_name': b['norm_name'], 'issues': b['issues'],
} for b in before_after]

path = OUT_DIR / 'model_validation_sample.parquet'
with pq.ParquetWriter(str(path), schema, compression='none') as w:
    w.write_table(pa.Table.from_pylist(records, schema=schema))

read_back = pq.read_table(str(path))
print(f"Output parquet: {path} | Rows: {read_back.num_rows}")
assert read_back.schema.equals(schema), "Schema mismatch"
print("Schema verified.")

# Report
case_preserved = 0; changed = 0; mixed_cases = []
for b in before_after:
    raw = b['raw_model']
    norm = b['norm_model']
    if raw is not None and isinstance(raw, str) and raw.strip():
        stripped_raw = raw.strip()
        stripped_norm = (norm or '').strip()
        if stripped_raw == stripped_norm:
            case_preserved += 1
        else:
            changed += 1
        if raw != raw.lower() or '/' in (raw or '') or '-' in (raw or '') or '.' in (raw or ''):
            mixed_cases.append((b['line'], raw, norm, raw == norm))

report_path = OUT_DIR / 'validation_summary.txt'
with open(report_path, 'w', encoding='utf-8') as f:
    f.write("=== Model Normalization Validation (Bounded Sample) ===\n")
    f.write(f"Source file: {SOURCE}\n")
    f.write(f"Source total lines: {sum(1 for _ in SOURCE.open('r', encoding='utf-8-sig'))}\n")
    f.write(f"Sample selected (max 1000): {len(samples)}\n")
    f.write(f"Output parquet: {path}\n")
    f.write(f"Output rows (verified read-back): {read_back.num_rows}\n")
    f.write(f"Schema verified: {str(read_back.schema.equals(schema))}\n")
    f.write(f"Case preserved (exact match after trim): {case_preserved}\n")
    f.write(f"Case/whitespace changed: {changed}\n")
    f.write(f"Mixed-case/punctuation/zero identifiers found: {len([m for m in mixed_cases if m[3]])}\n")
    f.write("\n=== Real before/after examples (up to 10) ===\n")
    for line, raw, norm, preserved in mixed_cases[:10]:
        f.write(f"Line {line}: raw={raw!r} -> norm={norm!r} (preserved={preserved})\n")
    f.write(f"\n=== Production parquet files ===\n")
    f.write("Not regenerated (no pipeline execution).\n")
    f.write("Status: Sample validation only; bounded (max 1000); isolated output directory.\n")

print(f"Report saved: {report_path}")
print(f"Case preserved: {case_preserved} | Changed: {changed} | Mixed cases (preserved exact): {len([m for m in mixed_cases if m[3]])}")
if mixed_cases:
    for m in mixed_cases[:10]:
        print(f"  line {m[0]}: raw={m[1]!r} -> norm={m[2]!r} (preserved={m[3]})")

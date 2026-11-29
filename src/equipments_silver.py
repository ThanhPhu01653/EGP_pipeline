import csv
import hashlib
import json
import logging
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation, localcontext
from pathlib import Path, PureWindowsPath
from functools import lru_cache

from equipment_normalization import units as unit_normalization
from equipment_normalization import origins as origin_normalization
from equipment_normalization import identity as identity_normalization
from equipment_normalization import product_groups as product_group_normalization
from equipment_normalization import identity_fixes
import review_decisions_stale

import pyarrow as pa
import pyarrow.parquet as pq

PROJECT_DIR = Path(__file__).resolve().parent.parent
CHECKPOINT_PATH = PROJECT_DIR / 'config' / 'equipments_checkpoint.json'
SILVER_DIR = PROJECT_DIR / 'data' / 'silver' / 'equipments'
REPORT_DIR = PROJECT_DIR / 'reports' / 'silver'
LOG_DIR = PROJECT_DIR / 'logs'
CSV_PATH = PROJECT_DIR / 'data' / 'silver' / 'equipments.csv'
PROCESS_ALL_CHUNKS = True
TRIAL_CHUNK_KEY = None  # Vi du: '2026-01-01_2026-01-08'
BATCH_SIZE = 1000
CSV_MAX_RECORDS = 10_000
EXAMPLE_LIMIT = 10
# Quy uoc du an: ngay gio khong co timezone duoc hieu la gio Viet Nam.
# Gia tri co offset duoc doi ve +07:00; cot timestamp luu gio dia phuong.
VN_TZ = timezone(timedelta(hours=7))
DECIMAL_PRECISION = 38
DECIMAL_SCALE = 15
logger = logging.getLogger(__name__)

FIELD_MAP = {
    'source_id': 'id',
    'tender_code': 'maTbmt',
    'buyer_code': 'maCdt',
    'buyer_name_raw': 'tenCdtBmt',
    'equipment_name_raw': 'tenThietBi',
    'model_raw': 'kyMaHieu',
    'brand_raw': 'nhanHieu',
    'manufacturer_raw': 'hangSanXuat',
    'category_raw': 'chungLoai',
    'hs_code_raw': 'maHs',
    'origin_raw': 'xuatXu',
    'unit_raw': 'donViTinh',
    'specification_raw': 'cauHinh',
    'manufacture_year_raw': 'namSanXuat',
    'registration_number_raw': 'soLuuHanh',
    'quantity_raw': 'khoiLuongDouble',
    'unit_price_raw': 'donGia',
    'published_at_raw': 'ngayDangTaiKqlcnt',
    'decision_at_raw': 'ngayBanHanhQuyetDinh',
    'supplier_codes_raw': 'winningCode',
    'supplier_names_raw': 'winningName',
    'locations_raw': 'diaDiem',
}
TEXT_COLUMNS = {
    'buyer_name': 'buyer_name_raw',
    'equipment_name': 'equipment_name_raw',
    'model': 'model_raw',
    'brand': 'brand_raw',
    'manufacturer': 'manufacturer_raw',
    'category': 'category_raw',
    'origin': 'origin_raw',
    'unit': 'unit_raw',
}
NUMBER_COLUMNS = {
    'quantity': 'quantity_raw',
    'unit_price': 'unit_price_raw',
}
DATETIME_COLUMNS = {
    'published_at': 'published_at_raw',
    'decision_at': 'decision_at_raw',
}
# Don vi duoc coi la "da chuan hoa" cho dinh danh: accepted (nam trong danh
# sach don vi chuan), mapped (alias duyet san) va package_parsed (quy cach parse
# duoc, vd 'hop 100 test'). auto_corrected la sua loi go
# bang SequenceMatcher, chua duoc ra soat mau nen KHONG dung de tao comparison_key.
IDENTITY_UNIT_STATUSES = frozenset({'accepted', 'mapped', 'package_parsed'})
PENDING_MANUFACTURER_STATUSES = frozenset({'needs_review', 'country_only'})
# Chi gan co thieu o cac truong can cho muc tieu phan tich hien tai.
REQUIRED_TEXT = {'equipment_name', 'model', 'manufacturer', 'unit'}
ID_COLUMNS = ('source_id', 'tender_code', 'buyer_code')
ARRAY_COLUMNS = ('supplier_codes_raw', 'supplier_names_raw', 'locations_raw')

# raw la chuoi de chap nhan du lieu nguon khong dong nhat kieu.
# Cac danh sach raw duoc luu thanh chuoi JSON; khong explode o bai nay.
SCHEMA = pa.schema(
    [pa.field(name, pa.string()) for name in FIELD_MAP]
    + [pa.field(name, pa.string()) for name in TEXT_COLUMNS]
    + [
        pa.field(name, pa.decimal128(DECIMAL_PRECISION, DECIMAL_SCALE))
        for name in NUMBER_COLUMNS
    ]
    + [pa.field(name, pa.timestamp('us')) for name in DATETIME_COLUMNS]
    + [
        pa.field('unit_standard', pa.string()),
        pa.field('unit_status', pa.string()),
        pa.field('unit_rule', pa.string()),
        pa.field('unit_similarity', pa.float64()),
        pa.field('package_unit', pa.string()),
        pa.field('package_content_amount', pa.int64()),
        pa.field('package_content_unit', pa.string()),
        pa.field('packaging_status', pa.string()),
        pa.field('packaging_rule', pa.string()),
        pa.field('unit_compare', pa.string()),
        pa.field('base_unit', pa.string()),
        pa.field('base_factor', pa.int64()),
        pa.field('price_per_base_unit', pa.decimal128(DECIMAL_PRECISION, DECIMAL_SCALE)),
        pa.field('origin_standard', pa.string()),
        pa.field('origin_status', pa.string()),
        pa.field('origin_rule', pa.string()),
        pa.field('origin_candidates', pa.string()),
        pa.field('origin_matches', pa.string()),
        pa.field('origin_reason', pa.string()),
        pa.field('manufacturer_key', pa.string()),
        pa.field('manufacturer_status', pa.string()),
        pa.field('manufacturer_rule', pa.string()),
        pa.field('manufacturer_nhieu_hang', pa.bool_()),
        pa.field('model_match_key', pa.string()),
        pa.field('model_loose', pa.string()),
        pa.field('model_status', pa.string()),
        pa.field('model_mo_ta', pa.bool_()),
        pa.field('model_nhieu_ma', pa.bool_()),
        pa.field('comparison_key', pa.string()),
        pa.field('identity_tier', pa.string()),
        pa.field('product_group_l1', pa.string()),
        pa.field('product_group_l2', pa.string()),
        pa.field('product_group_source', pa.string()),
        pa.field('published_date', pa.date32()),
        pa.field('decision_date', pa.date32()),
        pa.field('source_file', pa.string()),
        pa.field('source_line', pa.int64()),
        pa.field('source_chunk', pa.string()),
        pa.field('transform_run_id', pa.string()),
        pa.field('has_issues', pa.bool_()),
        pa.field('issue_count', pa.int32()),
        pa.field('issues_json', pa.string()),
    ],
    metadata={
        b'silver_stage': b'unit_packaging_origin_identity_product_group_v3',
        b'timestamp_convention': b'Vietnam local wall time UTC+07',
        b'raw_arrays': b'JSON strings; not flattened',
        b'origin_lists': b'JSON strings; match offsets refer to origin_raw',
        b'identity_tier': b'identified|pending|unidentified; comparison_key only when identified',
        b'unit_compare': b'package_amount_content_unit when packaging parsed, else unit_standard',
        b'comparison_key': b'manufacturer_key|model_loose|unit_compare (model_loose = model_match_key keeping letters/digits only)',
        b'model_mo_ta': b'flag only (not removed from identified): model_raw looks like a description; config in identity_fixes.py',
        b'manufacturer_nhieu_hang': b'flag only: manufacturer_raw is a numbered list (1. A 2. B); key unchanged; identity_fixes.is_manufacturer_numbered_list',
        b'model_nhieu_ma': b'flag only: model_raw holds >= 2 distinct codes (split on newline ; comma, not on /); key and price unchanged; identity_fixes.split_model_codes',
        b'unit_equivalence': b'unit_compare/comparison_key/base_unit may be rewritten by apply_unit_equivalence (count units with similar median price; base_factor stays 1); config/unit_equivalence_rules.json',
        b'price_per_base_unit': b'unit_price / base_factor, ROUND_HALF_EVEN to 15 decimals; null if no price > 0 or unit not standardized',
        b'product_group': b'product_group_l1/l2 by config/product_group_rules.json; source hs|keyword|keyword_fallback|key_majority|unclassified',
    },
)


def setup_logging(run_id):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f'equipments_silver_{run_id}.log'
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)s | %(message)s',
        handlers=[
            logging.FileHandler(log_path, encoding='utf-8'),
            logging.StreamHandler(),
        ],
        force=True,
    )
    logger.info('File log: %s', log_path)


# BOM (U+FEFF) va ky tu do rong 0 (U+200B/C/D) lan trong du lieu nguon; bo truoc khi chuan hoa.
INVISIBLE_CHARS = dict.fromkeys(map(ord, '\ufeff\u200b\u200c\u200d'))


def clean_text(value, lowercase=True):
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError(f'Can chuoi, nhan {type(value).__name__}')
    text = ' '.join(unicodedata.normalize('NFC', value.translate(INVISIBLE_CHARS)).split())
    return (text.lower() if lowercase else text) or None


def clean_text_preserve(value):
    """NFC normalization, trim leading/trailing whitespace, preserve case,
    punctuation, leading zeros, and internal whitespace."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError(f'Can chuoi, nhan {type(value).__name__}')
    text = unicodedata.normalize('NFC', value.translate(INVISIBLE_CHARS))
    text = text.strip()
    return text if text else None


def parse_decimal(value):
    if value is None:
        return None

    if isinstance(value, str) and not value.strip():
        return None

    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float, str, Decimal))
    ):
        raise TypeError(
            f"Kiểu số không hợp lệ: {type(value).__name__}"
        )

    try:
        number = Decimal(str(value).strip())

    except InvalidOperation as error:
        raise ValueError(
            "Không chuyển được thành số"
        ) from error

    if not number.is_finite():
        raise ValueError("Số không hữu hạn")

    integer_digits = DECIMAL_PRECISION - DECIMAL_SCALE
    type_name = (
        f"decimal128({DECIMAL_PRECISION}, {DECIMAL_SCALE})"
    )

    if number != 0 and number.adjusted() >= integer_digits:
        raise ValueError(f"Vượt phạm vi {type_name}")

    # Ví dụ scale = 15 → quantum = 0.000000000000001
    quantum = Decimal(f"1e-{DECIMAL_SCALE}")

    try:
        with localcontext() as context:
            context.prec = DECIMAL_PRECISION + 2
            scaled = number.quantize(quantum)

    except InvalidOperation as error:
        raise ValueError(
            f"Không biểu diễn được bằng {type_name}"
        ) from error

    # Không chấp nhận việc làm tròn làm thay đổi giá trị.
    if scaled != number:
        raise ValueError(
            f"Có phần thập phân vượt độ chính xác "
            f"{DECIMAL_SCALE} chữ số; không tự làm tròn"
        )

    return scaled


def parse_datetime(value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError(f'Can chuoi ngay gio, nhan {type(value).__name__}')
    text = value.strip()
    if not text:
        return None
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}(?:[T ].+)?', text):
        raise ValueError('Ngay gio khong dung dang ISO YYYY-MM-DD...')
    if text.endswith('Z'):
        text = text[:-1] + '+00:00'
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(VN_TZ).replace(tzinfo=None)
    return parsed


def map_equipment_record(row, source_file, source_line):
    record = {target: row.get(source) for target, source in FIELD_MAP.items()}
    record['source_file'] = str(source_file)
    record['source_line'] = source_line
    return record


def normalize_equipment_text(record):
    result, issues = record.copy(), []
    for target, source in TEXT_COLUMNS.items():
        try:
            if target == 'model':
                result[target] = clean_text_preserve(record.get(source))
            else:
                result[target] = clean_text(record.get(source))
            if result[target] is None and target in REQUIRED_TEXT:
                issues.append({'field': source, 'issue': 'missing_text'})
        except TypeError as error:
            result[target] = None
            issues.append(
                {
                    'field': source,
                    'issue': 'invalid_text_type',
                    'message': str(error),
                }
            )
    return result, issues


def normalize_equipment_numbers(record):
    result, issues = record.copy(), []
    for target, source in NUMBER_COLUMNS.items():
        try:
            number = parse_decimal(record.get(source))
            result[target] = number
            if number is None:
                issues.append({'field': source, 'issue': 'missing_number'})
            elif number <= 0:
                issues.append(
                    {
                        'field': source,
                        'issue': 'non_positive_number',
                        'value': str(number),
                    }
                )
        except (TypeError, ValueError) as error:
            result[target] = None
            issues.append(
                {
                    'field': source,
                    'issue': 'invalid_number',
                    'message': str(error),
                }
            )
    return result, issues


def normalize_equipment_dates(record):
    result, issues = record.copy(), []
    for target, source in DATETIME_COLUMNS.items():
        try:
            result[target] = parse_datetime(record.get(source))
            if result[target] is None:
                issues.append({'field': source, 'issue': 'missing_datetime'})
        except (TypeError, ValueError, OverflowError) as error:
            result[target] = None
            issues.append(
                {
                    'field': source,
                    'issue': 'invalid_datetime',
                    'message': str(error),
                }
            )
    for target, source in [
        ('published_date', 'published_at'),
        ('decision_date', 'decision_at'),
    ]:
        result[target] = result[source].date() if result[source] is not None else None
    return result, issues


@lru_cache(maxsize=50000)
def cached_unit_fields(unit):
    # Chỉ tính fuzzy matching một lần cho mỗi cách ghi đơn vị.
    result = unit_normalization.normalize_unit_fields(unit)
    amount = result.get('package_content_amount')
    if amount is not None and amount > 2**63 - 1:
        result.update(package_unit=None, package_content_amount=None,
                      package_content_unit=None, packaging_status='needs_review',
                      packaging_rule=None)
    return result


@lru_cache(maxsize=50000)
def cached_origin_fields(origin):
    # Cache theo raw để vị trí bằng chứng luôn trỏ đúng chuỗi gốc.
    return origin_normalization.normalize_origin(origin)


@lru_cache(maxsize=200000)
def cached_identity_fields(manufacturer, model):
    # Cache theo cap (hang, model) da lam sach; chi giu cac cot Silver can luu.
    result = identity_normalization.normalize_identity_fields(manufacturer, model)
    return {
        name: result[name]
        for name in (
            'manufacturer_key', 'manufacturer_status', 'manufacturer_rule',
            'model_match_key', 'model_loose', 'model_status',
        )
    }


def derive_identity_tier(fields, unit_status, unit_compare):
    """Tra ve (identity_tier, comparison_key) cho mot dong.

    identified   : hang accepted + model present + don vi accepted/mapped/package_parsed.
    pending      : hang needs_review/country_only + model present.
    unidentified : con lai (gom ca hang accepted + model present nhung don vi
                   chua chuan hoa; khong tu y ha cap hay nang cap).
    comparison_key = manufacturer_key|model_loose|unit_compare, chi khi
    identified (model_loose rong, vd model chi gom dau cau, thi khong identified). Co 'model qua chung' KHONG tinh o Silver (lam o Gold).
    """
    model_present = fields['model_status'] == 'present'
    if (
        fields['manufacturer_status'] == 'accepted'
        and model_present
        and fields.get('model_loose')
        and unit_status in IDENTITY_UNIT_STATUSES
        and unit_compare
    ):
        key = '|'.join(
            (fields['manufacturer_key'], fields['model_loose'], unit_compare)
        )
        return 'identified', key
    if fields['manufacturer_status'] in PENDING_MANUFACTURER_STATUSES and model_present:
        return 'pending', None
    return 'unidentified', None


def compute_price_per_base_unit(unit_price, base_factor):
    """Gia moi don vi goc = donGia / base_factor. Tra ve (gia, da_lam_tron).

    Chia bang Decimal do chinh xac cao roi lam tron RO RANG ve 15 chu so thap phan (ROUND_HALF_EVEN, dung
    voi cot decimal128(38,15)); 'da_lam_tron' = True khi phep chia khong chinh xac trong 15 chu so, de
    bao cao dem so dong bi lam tron. None neu thieu donGia > 0 hoac don vi chua chuan hoa."""
    if unit_price is None or base_factor is None or unit_price <= 0:
        return None, False
    with localcontext() as context:
        context.prec = 80
        exact = unit_price / base_factor
        rounded = exact.quantize(Decimal(1).scaleb(-DECIMAL_SCALE), rounding=ROUND_HALF_EVEN)
    return rounded, rounded != exact


def resolve_checkpoint_path(raw_path):
    """Duong dan Windows trong checkpoint -> duong dan trong du an (Docker).

    Checkpoint ghi 'D:\\...\\data\\bronze\\...'; lay phan tu thu muc 'data'
    tro di va gan vao PROJECT_DIR. Duong dan POSIX giu nguyen.
    """
    if '\\' in raw_path or re.match(r'^[A-Za-z]:', raw_path):
        parts = PureWindowsPath(raw_path).parts
        if 'data' not in parts:
            raise ValueError(f'Khong anh xa duoc duong dan Windows: {raw_path}')
        return PROJECT_DIR.joinpath(*parts[parts.index('data'):])
    path = Path(raw_path)
    return path if path.is_absolute() else PROJECT_DIR / path


def transform_equipment(row, source_file, source_line):
    record = map_equipment_record(row, source_file, source_line)
    issues = []
    for normalize in (
        normalize_equipment_text,
        normalize_equipment_numbers,
        normalize_equipment_dates,
    ):
        record, found = normalize(record)
        issues.extend(found)
    record.update(cached_unit_fields(record.get('unit')))
    record.update(
        unit_normalization.base_unit_fields(
            record.get('unit_standard'), record.get('unit_status'),
            record.get('package_content_amount'), record.get('package_content_unit'),
        )
    )
    record['price_per_base_unit'], record['price_per_base_unit_rounded'] = compute_price_per_base_unit(
        record.get('unit_price'), record.get('base_factor')
    )
    origin = record.get('origin_raw')
    record.update(
        cached_origin_fields(origin)
        if origin is None or isinstance(origin, str)
        else origin_normalization.normalize_origin(origin)
    )
    record.update(
        cached_identity_fields(record.get('manufacturer'), record.get('model'))
    )
    # C (12/11): chi gan co, KHONG loai khoi identified.
    record['model_mo_ta'] = identity_fixes.is_model_mo_ta(record.get('model_raw'), record.get('equipment_name'))
    # 23/11: chi gan co, khong gop/xoa/doi key. manufacturer_raw la chuoi goc truoc khi chuan hoa.
    record['manufacturer_nhieu_hang'] = identity_fixes.is_manufacturer_numbered_list(record.get('manufacturer_raw'))
    record['model_nhieu_ma'] = identity_fixes.is_model_nhieu_ma(record.get('model_raw'))
    record['identity_tier'], record['comparison_key'] = derive_identity_tier(
        record, record.get('unit_status'), record.get('unit_compare')
    )
    hs_raw = record.get('hs_code_raw')
    record.update(
        product_group_normalization.classify_row(
            record.get('equipment_name'), None if hs_raw is None else str(hs_raw)
        )
    )
    for field in ID_COLUMNS:
        value = record[field]
        if value is None or (isinstance(value, str) and not value.strip()):
            issues.append({'field': field, 'issue': 'missing_identifier'})
            record[field] = None
        elif not isinstance(value, str):
            issues.append({'field': field, 'issue': 'invalid_identifier_type'})
            record[field] = None
        # Khong tu doi chu hoa/thuong hay trim ma nghiep vu.
    for field in ARRAY_COLUMNS:
        value = record[field]
        if value is None or value == []:
            issues.append({'field': field, 'issue': 'missing_list'})
        elif not isinstance(value, list):
            issues.append({'field': field, 'issue': 'invalid_list_type'})
    return record, issues


def raw_to_string(value):
    """Cot raw luu text; Decimal trong nested JSON duoc bieu dien bang chuoi.
    Bronze van la ban goc chinh xac de doi chieu kieu du lieu.
    """
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, (dict, list, bool)):
        return json.dumps(value, ensure_ascii=False, default=str)
    return str(value)


def prepare_parquet_record(record, issues, chunk, run_id):
    result = record.copy()
    for field in FIELD_MAP:
        result[field] = raw_to_string(record[field])
    for field in ('origin_candidates', 'origin_matches'):
        result[field] = json.dumps(record[field], ensure_ascii=False)
    result.update(
        source_chunk=chunk,
        transform_run_id=run_id,
        has_issues=bool(issues),
        issue_count=len(issues),
        issues_json=json.dumps(issues, ensure_ascii=False),
    )
    return result


def save_report(path, report):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    with temp.open('w', encoding='utf-8') as file:
        json.dump(report, file, ensure_ascii=False, indent=2)
    temp.replace(path)


def load_entries():
    with CHECKPOINT_PATH.open('r', encoding='utf-8-sig') as file:
        checkpoint = json.load(file)
    completed = checkpoint.get('completed')
    if not isinstance(completed, dict) or not completed:
        raise ValueError('Checkpoint thieu completed hoac chua co chunk')
    entries, paths = [], set()
    for key, saved in sorted(completed.items()):
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}_\d{4}-\d{2}-\d{2}', key):
            raise ValueError(f'Key chunk khong hop le: {key}')
        start, end = date.fromisoformat(key[:10]), date.fromisoformat(key[11:])
        if end < start:
            raise ValueError(f'Khoang ngay dao nguoc: {key}')
        if (
            not isinstance(saved, dict)
            or type(saved.get('rows')) is not int
            or saved['rows'] < 0
        ):
            raise ValueError(f'Checkpoint rows khong hop le: {key}')
        path = resolve_checkpoint_path(saved['path']).resolve()
        if path in paths:
            raise ValueError(f'Checkpoint lap duong dan: {path}')
        paths.add(path)
        entries.append((key, path, saved['rows']))
    if PROCESS_ALL_CHUNKS:
        return entries
    if TRIAL_CHUNK_KEY is not None:
        selected = [item for item in entries if item[0] == TRIAL_CHUNK_KEY]
        if not selected:
            raise ValueError(f'Khong tim thay chunk: {TRIAL_CHUNK_KEY}')
        return selected
    return [next((item for item in entries if item[2] > 0), entries[0])]


def process_equipment_file(chunk, source_path, expected_rows, run_id):
    start = date.fromisoformat(chunk[:10])
    output = (
        SILVER_DIR
        / f'year_{start.year}'
        / f'month_{start.month}'
        / f'equipments_{chunk}.parquet'
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix('.parquet.tmp')
    report_path = REPORT_DIR / f'equipment_{chunk}_{run_id}.json'
    stats = dict(
        chunk=chunk,
        run_id=run_id,
        source_file=str(source_path),
        output_file=str(output),
        status='running',
        expected_rows=expected_rows,
        total_lines=0,
        blank_lines=0,
        invalid_json=0,
        not_object=0,
        transformed_records=0,
        records_with_issues=0,
        records_without_issues=0,
        parquet_rows=0,
        examples=[],
        issue_counts={},
        origin_rules_sha256=origin_normalization.ORIGIN_RULES['config_sha256'],
    )
    counts, batch = Counter(), []
    unit_counts, packaging_counts = Counter(), Counter()
    origin_counts = Counter()
    origin_rule_counts = Counter()
    origin_candidate_review_rows = 0
    manufacturer_counts, model_counts, tier_counts = Counter(), Counter(), Counter()
    mo_ta_counts = Counter()
    flag_counts = Counter()
    price_counts, product_group_counts = Counter(), Counter()
    source_before = source_path.stat()
    logger.info(
        'Chunk %s | Nguon: %s | Mong doi: %s dong',
        chunk,
        source_path,
        expected_rows,
    )
    temp.unlink(missing_ok=True)
    try:
        with pq.ParquetWriter(temp, SCHEMA, compression='snappy') as writer:
            with source_path.open('r', encoding='utf-8-sig') as file:
                for line_number, line in enumerate(file, 1):
                    stats['total_lines'] += 1
                    if not line.strip():
                        stats['blank_lines'] += 1
                        continue
                    try:
                        row = json.loads(line, parse_float=Decimal)
                    except json.JSONDecodeError as error:
                        stats['invalid_json'] += 1
                        if len(stats['examples']) < EXAMPLE_LIMIT:
                            stats['examples'].append(
                                dict(
                                    source_line=line_number,
                                    issue='invalid_json',
                                    message=error.msg,
                                )
                            )
                        continue
                    if not isinstance(row, dict):
                        stats['not_object'] += 1
                        if len(stats['examples']) < EXAMPLE_LIMIT:
                            stats['examples'].append(
                                dict(source_line=line_number, issue='not_object')
                            )
                        continue
                    record, issues = transform_equipment(
                        row,
                        source_path,
                        line_number,
                    )
                    unit_counts[record['unit_status']] += 1
                    packaging_counts[record['packaging_status']] += 1
                    origin_counts[record['origin_status']] += 1
                    manufacturer_counts[record['manufacturer_status']] += 1
                    model_counts[record['model_status']] += 1
                    tier_counts[record['identity_tier']] += 1
                    if record['model_mo_ta']:
                        mo_ta_counts['all'] += 1
                        if record['identity_tier'] == 'identified':
                            mo_ta_counts['identified'] += 1
                    for flag_name in ('manufacturer_nhieu_hang', 'model_nhieu_ma'):
                        if record[flag_name]:
                            flag_counts[f'{flag_name}.all'] += 1
                            if record['identity_tier'] == 'identified':
                                flag_counts[f'{flag_name}.identified'] += 1
                    if record['price_per_base_unit'] is not None:
                        price_counts['price_per_base_unit_rows'] += 1
                        price_counts['price_per_base_unit_rounded_rows'] += int(record['price_per_base_unit_rounded'])
                    if record['base_unit'] is not None:
                        price_counts['base_unit_rows'] += 1
                    product_group_counts[record['product_group_source']] += 1
                    if record['origin_rule']:
                        origin_rule_counts[record['origin_rule']] += 1
                    if (record['origin_status'] in {'needs_review', 'multiple_candidates', 'scoped_origin'}
                            and record['origin_candidates']):
                        origin_candidate_review_rows += 1
                    stats['transformed_records'] += 1
                    stats['records_with_issues' if issues else 'records_without_issues'] += 1
                    for issue in issues:
                        counts[
                            f"{issue['field']}.{issue['issue']}"
                        ] += 1
                    if issues and len(stats['examples']) < EXAMPLE_LIMIT:
                        stats['examples'].append(
                            dict(
                                source_line=line_number,
                                source_id=record['source_id'],
                                issues=issues,
                            )
                        )
                    batch.append(
                        prepare_parquet_record(record, issues, chunk, run_id)
                    )
                    if len(batch) >= BATCH_SIZE:
                        writer.write_table(pa.Table.from_pylist(batch, schema=SCHEMA))
                        batch.clear()
                        logger.info(
                            '%s | Da xu ly %s dong',
                            chunk,
                            stats['transformed_records'],
                        )
                if batch:
                    writer.write_table(pa.Table.from_pylist(batch, schema=SCHEMA))
                    batch.clear()
        source_after = source_path.stat()
        if (source_before.st_size, source_before.st_mtime_ns) != (
            source_after.st_size,
            source_after.st_mtime_ns,
        ):
            raise ValueError(
                'File Bronze thay doi trong khi doc; dung crawler roi chay lai'
            )
        if stats['invalid_json'] or stats['not_object']:
            raise ValueError(
                'Bronze co JSON loi/khong phai object; khong cong bo Parquet thieu dong'
            )
        if stats['transformed_records'] != expected_rows:
            raise ValueError('So dong chuyen doi khong khop checkpoint')
        if sum(origin_counts.values()) != stats['transformed_records']:
            raise ValueError('Tổng trạng thái xuất xứ không khớp số bản ghi chuyển đổi')
        if sum(tier_counts.values()) != stats['transformed_records']:
            raise ValueError('Tổng identity_tier không khớp số bản ghi chuyển đổi')
        # Doc lai tung batch de xac minh schema va toan bo so dong, khong nap ca file.
        with pq.ParquetFile(temp) as parquet:
            if not parquet.schema_arrow.equals(SCHEMA, check_metadata=False):
                raise ValueError('Schema Parquet khong khop')
            for read_batch in parquet.iter_batches(batch_size=BATCH_SIZE):
                stats['parquet_rows'] += read_batch.num_rows
        if stats['parquet_rows'] != expected_rows:
            raise ValueError('So dong Parquet khong khop checkpoint')
        temp.replace(output)
        stats['status'] = 'completed'
    except BaseException as error:
        stats['status'] = 'failed'
        stats['error'] = f'{type(error).__name__}: {error}'
        raise
    finally:
        temp.unlink(missing_ok=True)
        stats['issue_counts'] = dict(counts)
        stats['unit_status_counts'] = dict(unit_counts)
        stats['packaging_status_counts'] = dict(packaging_counts)
        stats['origin_status_counts'] = dict(origin_counts)
        stats['origin_rule_counts'] = dict(origin_rule_counts)
        stats['manufacturer_status_counts'] = dict(manufacturer_counts)
        stats['model_status_counts'] = dict(model_counts)
        stats['identity_tier_counts'] = dict(tier_counts)
        stats['model_mo_ta_counts'] = dict(mo_ta_counts)
        stats['flag_counts'] = dict(flag_counts)
        stats['price_per_base_unit_counts'] = dict(price_counts)
        stats['product_group_source_counts_before_key_majority'] = dict(product_group_counts)
        stats['origin_candidate_review_rows'] = origin_candidate_review_rows
        stats['finished_at'] = datetime.now(VN_TZ).isoformat(timespec='seconds')
        save_report(report_path, stats)
        logger.info('Report: %s', report_path)
    logger.info('Đơn vị: %s | Quy cách: %s', dict(unit_counts), dict(packaging_counts))
    logger.info('Xuất xứ: %s', dict(origin_counts))
    logger.info(
        'Định danh | hãng: %s | model: %s | tier: %s',
        dict(manufacturer_counts), dict(model_counts), dict(tier_counts),
    )
    logger.info('Da luu %s dong -> %s', stats['parquet_rows'], output)
    if counts:
        logger.warning(
            '%s | Ban ghi co van de: %s | Tong hop: %s',
            chunk,
            stats['records_with_issues'],
            dict(counts),
        )
    return stats


def apply_unit_equivalence(files, run_id):
    """A (chot 12/11): don vi dem tuong duong theo bang chung gia, buoc hau xu ly toan bo chunk.

    Trong cung (manufacturer_key, model_loose) cua dong identified, cac unit_compare thuoc nhom dem
    (config/unit_equivalence_rules.json) duoc coi la mot khi moi ben du dong co gia > 0 va ty le gia trung vi nam
    trong khoang da duyet. Can nhin moi dong cua (hang, model) nen chay SAU khi ghi xong moi chunk va TRUOC
    apply_key_majority (nhom hang dung comparison_key). Cung co che doc/ghi nhu apply_key_majority: doc tung file
    Parquet bang pyarrow, ghi lai tung file (cung thu tu dong, cung schema). Chi doi unit_compare, comparison_key va base_unit
    (chot 15/11, phuong an 1: base_unit tinh truoc buoc A nen phai doi theo, neu khong mot comparison_key co hai base_unit).
    Dong bi doi phai co base_factor = 1 va base_unit = unit_compare cu, khong thi dung (identity_fixes.rebase_unit_after_equivalence)."""
    rules = identity_fixes.load_unit_equivalence_rules()
    read_columns = ['manufacturer_key', 'model_loose', 'unit_compare', 'unit_price', 'identity_tier']
    groups = defaultdict(dict)     # (hang, model_loose) -> {don_vi: [so_dong, [gia > 0]]}
    for stats in files:
        table = pq.read_table(stats['output_file'], columns=read_columns)
        mks, mls, ucs, prices, tiers = (table[name].to_pylist() for name in read_columns)
        for mk, ml, uc, price, tier in zip(mks, mls, ucs, prices, tiers):
            if tier != 'identified' or uc not in rules['count_units']:
                continue
            entry = groups[(mk, ml)].setdefault(uc, [0, []])
            entry[0] += 1
            if price is not None and price > 0:
                entry[1].append(price)
    unit_map, merged_groups = {}, 0
    for (mk, ml), units in groups.items():
        if len(units) < 2:
            continue
        mapping = identity_fixes.unit_equivalence_map(units, rules)
        merged_groups += bool(mapping)
        for unit, representative in mapping.items():
            unit_map[(mk, ml, unit)] = representative
    groups.clear()
    changed_rows = 0
    write_columns = ['manufacturer_key', 'model_loose', 'unit_compare', 'comparison_key', 'base_unit', 'base_factor', 'identity_tier']
    for stats in files:
        path = Path(stats['output_file'])
        table = pq.read_table(path)
        if table.num_rows != stats['parquet_rows']:
            raise ValueError(f"So dong Parquet lech khi ap unit_equivalence: {stats['chunk']}")
        data = {name: table[name].to_pylist() for name in write_columns}
        changed = 0
        for index in range(table.num_rows):
            if data['identity_tier'][index] != 'identified':
                continue
            representative = unit_map.get(
                (data['manufacturer_key'][index], data['model_loose'][index], data['unit_compare'][index])
            )
            if representative is not None:
                data['base_unit'][index] = identity_fixes.rebase_unit_after_equivalence(
                    data['base_unit'][index], data['base_factor'][index], data['unit_compare'][index], representative
                )
                data['unit_compare'][index] = representative
                data['comparison_key'][index] = '|'.join(
                    (data['manufacturer_key'][index], data['model_loose'][index], representative)
                )
                changed += 1
        if changed:
            for name in ('unit_compare', 'comparison_key', 'base_unit'):
                table = table.set_column(
                    table.schema.get_field_index(name), SCHEMA.field(name), pa.array(data[name], pa.string())
                )
            table = table.replace_schema_metadata(SCHEMA.metadata)
            temp = path.with_suffix('.parquet.tmp')
            try:
                pq.write_table(table, temp, compression='snappy')
                with pq.ParquetFile(temp) as check:
                    if check.metadata.num_rows != stats['parquet_rows'] or not check.schema_arrow.equals(SCHEMA, check_metadata=False):
                        raise ValueError(f"Parquet sau unit_equivalence khong hop le: {stats['chunk']}")
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)
        changed_rows += changed
        stats['unit_equivalence_rows'] = changed
        save_report(REPORT_DIR / f"equipment_{stats['chunk']}_{run_id}.json", stats)
    try:
        import resource
        peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    except ImportError:  # Windows khong co module resource
        peak_mb = None
    logger.info('Don vi tuong duong | %s nhom (hang, model) gop, %s don vi bi doi, %s dong doi unit_compare | RAM dinh den buoc nay: %s MB',
                merged_groups, len(unit_map), changed_rows, None if peak_mb is None else round(peak_mb))
    return {'merged_groups': merged_groups, 'unit_pairs_mapped': len(unit_map), 'rows_changed': changed_rows,
            'peak_rss_mb_after_step': None if peak_mb is None else round(peak_mb)}


def apply_key_majority(files, run_id):
    """Buoc 3 cua nhom hang: dong chua gan (unclassified) lay nhom da so cua comparison_key.

    Can nhin toan bo dong cua key nen chay SAU khi ghi xong moi chunk: doc cot comparison_key +
    product_group_* cua moi file Parquet, tinh nhom da so (>= 60%, key co >= 2 dong da gan boi HS/tu khoa),
    roi ghi lai tung file (cung thu tu dong, cung schema). Cap nhat dem trong bao cao tung chunk."""
    columns = ['comparison_key', 'product_group_l1', 'product_group_l2', 'product_group_source']
    counts = defaultdict(Counter)
    for stats in files:
        table = pq.read_table(stats['output_file'], columns=columns)
        keys, l1s, l2s, sources = (table[name].to_pylist() for name in columns)
        for key, l1, l2, source in zip(keys, l1s, l2s, sources):
            if key and source in ('hs', 'keyword'):
                counts[key][product_group_normalization.group_id(l1, l2)] += 1
    majority = product_group_normalization.key_majority(counts)
    totals = Counter()
    changed_rows = 0
    for stats in files:
        path = Path(stats['output_file'])
        table = pq.read_table(path)
        if table.num_rows != stats['parquet_rows']:
            raise ValueError(f"So dong Parquet lech khi ap key_majority: {stats['chunk']}")
        data = {name: table[name].to_pylist() for name in columns}
        changed = 0
        for index, (key, source) in enumerate(zip(data['comparison_key'], data['product_group_source'])):
            if source == 'unclassified' and key in majority:
                l1, l2 = product_group_normalization.split_group_id(majority[key])
                data['product_group_l1'][index], data['product_group_l2'][index] = l1, l2
                data['product_group_source'][index] = 'key_majority'
                changed += 1
        if changed:
            for name in columns[1:]:
                table = table.set_column(
                    table.schema.get_field_index(name), SCHEMA.field(name), pa.array(data[name], pa.string())
                )
            table = table.replace_schema_metadata(SCHEMA.metadata)
            temp = path.with_suffix('.parquet.tmp')
            try:
                pq.write_table(table, temp, compression='snappy')
                with pq.ParquetFile(temp) as check:
                    if check.metadata.num_rows != stats['parquet_rows'] or not check.schema_arrow.equals(SCHEMA, check_metadata=False):
                        raise ValueError(f"Parquet sau key_majority khong hop le: {stats['chunk']}")
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)
        changed_rows += changed
        stats['product_group_key_majority_rows'] = changed
        stats['product_group_source_counts'] = dict(Counter(data['product_group_source']))
        stats['product_group_l1_counts'] = dict(Counter(data['product_group_l1']))
        stats['product_group_l2_counts'] = {
            f'{a} / {b}': n
            for (a, b), n in Counter(zip(data['product_group_l1'], data['product_group_l2'])).items()
        }
        save_report(REPORT_DIR / f"equipment_{stats['chunk']}_{run_id}.json", stats)
        totals.update(data['product_group_source'])
    logger.info('Nhom hang | key_majority: %s key, %s dong | nguon: %s', len(majority), changed_rows, dict(totals))
    return {'majority_keys': len(majority), 'majority_rows': changed_rows, 'source_counts': dict(totals)}


def csv_value(value):
    if value is None:
        return ''
    if isinstance(value, Decimal):
        text = format(value, 'f')
        return text.rstrip('0').rstrip('.') if '.' in text else text
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def select_latest_csv_slices(files, limit=CSV_MAX_RECORDS):
    if type(limit) is not int or limit <= 0:
        raise ValueError('CSV_MAX_RECORDS phai la so nguyen duong')

    ordered_files = sorted(
        files,
        key=lambda stats: (
            date.fromisoformat(stats['chunk'][:10]),
            date.fromisoformat(stats['chunk'][11:]),
        ),
        reverse=True,
    )
    remaining = limit
    slices = []

    for stats in ordered_files:
        file_rows = stats['parquet_rows']
        if type(file_rows) is not int or file_rows < 0:
            raise ValueError(
                f"Số dòng Parquet không hợp lệ: {stats['chunk']}"
            )

        selected_rows = min(file_rows, remaining)
        if selected_rows:
            slices.append(
                (stats, file_rows - selected_rows, selected_rows)
            )
            remaining -= selected_rows

        if remaining == 0:
            break

    slices.reverse()
    return slices, limit - remaining


def export_combined_csv(files, expected_rows, run_id):
    """Xuất tối đa CSV_MAX_RECORDS (10.000) dòng mới nhất từ Parquet của lượt chạy."""
    available_rows = sum(stats['parquet_rows'] for stats in files)
    if available_rows != expected_rows:
        raise ValueError(
            f'Tổng số dòng Parquet lệch: {available_rows}/{expected_rows}'
        )

    slices, selected_rows = select_latest_csv_slices(files)
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp = CSV_PATH.with_name(CSV_PATH.name + '.' + run_id + '.tmp')
    written = 0
    try:
        with temp.open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(SCHEMA.names)
            for index, (stats, row_offset, row_count) in enumerate(slices, 1):
                with pq.ParquetFile(stats['output_file']) as parquet:
                    if not parquet.schema_arrow.equals(SCHEMA, check_metadata=False):
                        raise ValueError('Schema không khớp khi xuất CSV')
                    if parquet.metadata.num_rows != stats['parquet_rows']:
                        raise ValueError('Số dòng Parquet thay đổi khi xuất CSV')

                    rows_to_skip = row_offset
                    rows_remaining = row_count
                    written_from_file = 0
                    for batch in parquet.iter_batches(batch_size=BATCH_SIZE):
                        if rows_to_skip >= batch.num_rows:
                            rows_to_skip -= batch.num_rows
                            continue

                        if rows_to_skip:
                            batch = batch.slice(rows_to_skip)
                            rows_to_skip = 0

                        if batch.num_rows > rows_remaining:
                            batch = batch.slice(0, rows_remaining)

                        for row in batch.to_pylist():
                            if row['transform_run_id'] != run_id:
                                raise ValueError('Parquet đã bị thay bởi lượt chạy khác')
                            writer.writerow([csv_value(row[name]) for name in SCHEMA.names])
                        rows_remaining -= batch.num_rows
                        written_from_file += batch.num_rows
                        if rows_remaining == 0:
                            break

                    if rows_remaining:
                        raise ValueError(
                            f"CSV không đọc đủ {row_count} dòng từ {stats['chunk']}"
                        )
                    written += written_from_file
                logger.info(
                    'CSV | %s/%s file | %s dòng',
                    index,
                    len(slices),
                    written,
                )
        if written != selected_rows:
            raise ValueError(f'CSV lệch số dòng: {written}/{selected_rows}')
        temp.replace(CSV_PATH)
    finally:
        temp.unlink(missing_ok=True)
    logger.info(
        'Đã xuất một CSV: %s | %s/%s dòng gần nhất',
        CSV_PATH,
        written,
        available_rows,
    )
    return {
        'path': str(CSV_PATH),
        'rows': written,
        'available_rows': available_rows,
        'limit': CSV_MAX_RECORDS,
        'run_id': run_id,
    }


def main():
    run_id = datetime.now(VN_TZ).strftime('%Y%m%d_%H%M%S_%f')
    setup_logging(run_id)
    summary_path = REPORT_DIR / f'equipment_run_{run_id}.json'
    summary = dict(
        run_id=run_id,
        status='running',
        stage='unit_packaging_origin_identity_product_group_silver',
        scope='all_checkpoint_chunks' if PROCESS_ALL_CHUNKS else 'one_chunk',
        files=[],
        total_parquet_rows=0,
    )
    try:
        if type(BATCH_SIZE) is not int or BATCH_SIZE <= 0:
            raise ValueError('BATCH_SIZE phai la so nguyen duong')
        unit_normalization.load_rules()
        cached_unit_fields.cache_clear()
        origin_normalization.load_rules()
        cached_origin_fields.cache_clear()
        rules_json = json.dumps(
            unit_normalization.PROFILE_RULES,
            ensure_ascii=False,
            sort_keys=True,
        )
        summary['rules_sha256'] = hashlib.sha256(rules_json.encode('utf-8')).hexdigest()
        summary['rules_snapshot'] = unit_normalization.PROFILE_RULES
        summary['origin_rules_sha256'] = origin_normalization.ORIGIN_RULES['config_sha256']
        summary['origin_rules_snapshot'] = origin_normalization.ORIGIN_RULES['config_snapshot']
        identity_normalization.load_rules()
        cached_identity_fields.cache_clear()
        identity_normalization.manufacturer_key.cache_clear()
        identity_normalization.model_status.cache_clear()
        summary['identity_rules_sha256'] = {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (
                identity_normalization.RULES_PATH,
                identity_normalization.ALIAS_RULES_PATH,
            )
        }
        product_group_normalization.load_rules()
        summary['product_group_rules_sha256'] = {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (
                product_group_normalization.RULES_PATH,
                PROJECT_DIR / 'config' / 'reference' / 'bhyt_phu_luc_01.csv',
            )
        }
        entries = load_entries()
        summary['selected_chunks'] = [key for key, _, _ in entries]
        logger.info(
            'Bat dau Silver | %s chunk | batch=%s',
            len(entries),
            BATCH_SIZE,
        )
        for chunk, path, expected in entries:
            stats = process_equipment_file(chunk, path, expected, run_id)
            summary['files'].append(stats)
            summary['total_parquet_rows'] += stats['parquet_rows']
        summary['unit_equivalence'] = apply_unit_equivalence(summary['files'], run_id)
        summary['product_group_key_majority'] = apply_key_majority(summary['files'], run_id)
        unit_totals, packaging_totals = Counter(), Counter()
        origin_totals = Counter()
        price_totals, product_group_l1_totals, product_group_l2_totals = Counter(), Counter(), Counter()
        origin_rule_totals = Counter()
        manufacturer_totals, model_totals, tier_totals = Counter(), Counter(), Counter()
        for stats in summary['files']:
            manufacturer_totals.update(stats['manufacturer_status_counts'])
            model_totals.update(stats['model_status_counts'])
            tier_totals.update(stats['identity_tier_counts'])
            unit_totals.update(stats['unit_status_counts'])
            packaging_totals.update(stats['packaging_status_counts'])
            origin_totals.update(stats['origin_status_counts'])
            origin_rule_totals.update(stats['origin_rule_counts'])
            price_totals.update(stats['price_per_base_unit_counts'])
            product_group_l1_totals.update(stats['product_group_l1_counts'])
            product_group_l2_totals.update(stats['product_group_l2_counts'])
        summary['price_per_base_unit_counts'] = dict(price_totals)
        summary['product_group_l1_counts'] = dict(product_group_l1_totals)
        summary['product_group_l2_counts'] = dict(product_group_l2_totals)
        summary['product_group_source_counts'] = summary['product_group_key_majority']['source_counts']
        summary['unit_status_counts'] = dict(unit_totals)
        summary['packaging_status_counts'] = dict(packaging_totals)
        summary['origin_status_counts'] = dict(origin_totals)
        summary['origin_rule_counts'] = dict(origin_rule_totals)
        summary['manufacturer_status_counts'] = dict(manufacturer_totals)
        summary['model_status_counts'] = dict(model_totals)
        summary['identity_tier_counts'] = dict(tier_totals)
        summary['model_mo_ta_counts'] = {
            name: sum(stats['model_mo_ta_counts'].get(name, 0) for stats in summary['files']) for name in ('all', 'identified')
        }
        summary['flag_counts'] = {
            name: sum(stats['flag_counts'].get(name, 0) for stats in summary['files'])
            for name in ('manufacturer_nhieu_hang.all', 'manufacturer_nhieu_hang.identified', 'model_nhieu_ma.all', 'model_nhieu_ma.identified')
        }
        summary['unit_equivalence_rules_sha256'] = hashlib.sha256(identity_fixes.UNIT_EQUIVALENCE_RULES_PATH.read_bytes()).hexdigest()
        total_rows = summary['total_parquet_rows']
        summary['identity_tier_percent'] = {
            tier: (count / total_rows * 100 if total_rows else 0)
            for tier, count in tier_totals.items()
        }
        summary['manufacturer_status_percent'] = {
            status: (count / total_rows * 100 if total_rows else 0)
            for status, count in manufacturer_totals.items()
        }
        if sum(tier_totals.values()) != total_rows:
            raise ValueError('Tổng identity_tier không khớp tổng dòng Parquet')
        summary['origin_candidate_review_rows'] = sum(
            stats['origin_candidate_review_rows'] for stats in summary['files']
        )
        if sum(origin_totals.values()) != summary['total_parquet_rows']:
            raise ValueError('Tổng trạng thái xuất xứ không khớp tổng dòng Parquet')
        summary['origin_standardized_rows'] = sum(
            origin_totals[status]
            for status in ('accepted', 'mapped', 'auto_corrected', 'extracted_single')
        )
        summary['origin_coverage_percent'] = (
            summary['origin_standardized_rows'] / summary['total_parquet_rows'] * 100
            if summary['total_parquet_rows'] else 0
        )
        summary['origin_exact_rows'] = origin_totals['accepted'] + origin_totals['mapped']
        summary['origin_auto_corrected_rows'] = origin_totals['auto_corrected']
        summary['origin_extracted_single_rows'] = origin_totals['extracted_single']
        organization_rule = origin_normalization.ORIGIN_RULES['decision_ids']['organization_country_tail']
        summary['origin_organization_tail_rows'] = origin_rule_totals[organization_rule]
        for group in ('exact', 'auto_corrected', 'extracted_single', 'candidate_review'):
            summary[f'origin_{group}_percent_all'] = (
                summary[f'origin_{group}_rows'] / summary['total_parquet_rows'] * 100
                if summary['total_parquet_rows'] else 0
            )
        if PROCESS_ALL_CHUNKS:
            summary['csv_export'] = export_combined_csv(
                summary['files'], summary['total_parquet_rows'], run_id)
        else:
            logger.info('Chạy thử một chunk: không ghi đè CSV toàn bộ')
            summary['csv_export'] = {'status': 'skipped_trial_run'}
        if PROCESS_ALL_CHUNKS:
            # Báo cáo quyết định lỗi thời (chỉ đọc, KHÔNG chặn lượt chạy): quyết định duyệt nào không còn khớp dữ liệu vừa chạy.
            try:
                summary['stale_decisions'] = review_decisions_stale.write_report(run_id, SILVER_DIR, REPORT_DIR / 'stale_decisions')
            except Exception as stale_error:  # noqa: BLE001
                logger.warning('Không ghi được báo cáo quyết định lỗi thời: %s', stale_error)
                summary['stale_decisions'] = {'status': 'failed', 'error': str(stale_error)}
        logger.info('Tổng đơn vị: %s | Tổng quy cách: %s', dict(unit_totals), dict(packaging_totals))
        logger.info(
            'Tổng xuất xứ: %s | Đã gán chuẩn: %s/%s (%.4f%%)',
            dict(origin_totals), summary['origin_standardized_rows'],
            summary['total_parquet_rows'], summary['origin_coverage_percent'],
        )
        logger.info(
            'Xuất xứ | Exact/alias=%s | Tự sửa=%s | Trích xuất=%s | Có ứng viên cần review=%s | Quy tắc=%s',
            summary['origin_exact_rows'], summary['origin_auto_corrected_rows'],
            summary['origin_extracted_single_rows'], summary['origin_candidate_review_rows'],
            dict(origin_rule_totals),
        )
        logger.info(
            'Định danh | tier: %s (%%: %s) | hãng: %s | model: %s',
            dict(tier_totals),
            {k: round(v, 4) for k, v in summary['identity_tier_percent'].items()},
            dict(manufacturer_totals), dict(model_totals),
        )
        logger.info('extracted_single là suy luận cấu trúc xuatXu, chưa xác minh xuất xứ từ hồ sơ')
        summary['status'] = 'completed' 
    except Exception as error:
        summary['status'] = 'failed'
        summary['error'] = f'{type(error).__name__}: {error}'
        logger.exception('Silver that bai; cac chunk da hoan thanh van duoc giu')
        raise
    finally:
        save_report(summary_path, summary)
        logger.info('Report lan chay: %s', summary_path)
    logger.info(
        'Hoan thanh: %s file, %s dong',
        len(summary['files']),
        summary['total_parquet_rows'],
    )


if __name__ == '__main__':
    try:
        main()
    except Exception:
        raise SystemExit(1)

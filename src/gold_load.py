"""Nạp Gold (lược đồ sao) từ Silver đã đóng sang PostgreSQL. Thiết kế: docs/gold_design.md; hướng dẫn: docs/gold_setup.md.

Luồng (mỗi lượt xóa và dựng lại toàn bộ, D6):
  1. đọc Silver bằng DuckDB (chỉ khi MỌI file Parquet chỉ có đúng một run; không truyền --silver-run thì tự lấy run duy nhất đó, có nhiều
     hơn một run thì dừng; truyền --silver-run thì run phải đúng bằng giá trị đó), ATTACH PostgreSQL (biến PG* trong .env);
  2. dựng 8 bảng chiều từ Silver (truy vấn gộp, không nạp Silver vào RAM của Python), ghi vào schema gold_staging
     (DDL: sql/gold/01_schema.sql); rồi nạp fact THEO TỪNG LÔ file Parquet (--batch-files), mỗi lô tra khóa ngoại trong DuckDB,
     đẩy sang bảng đệm gold_staging._fact_batch và chèn vào fact bằng SQL phía PostgreSQL (nhân so_luong x don_gia bằng numeric chính xác);
  3. đối chiếu Silver <-> gold_staging, ghi reports/gold_load/reconcile_<thời điểm>.json;
  4. đạt hết (và không phải chế độ --sample) -> trong MỘT giao dịch xóa schema gold cũ và đổi tên gold_staging thành gold;
     không đạt -> dừng, giữ gold cũ (gold_staging giữ nguyên để xem).
Không đụng Silver, Bronze, config. Tầng 3 (price_flag), etl_run_log: làm sau (price_flag để NULL).

Chạy (thư mục gốc repo):
  Windows  : .\\.venv\\Scripts\\python.exe src\\gold_load.py
  Sandbox  : PGHOST=host.docker.internal .venv-docker/bin/python src/gold_load.py --sample 5       (chỉ chạy thử, không đổi tên)
  Windows đủ: .\\.venv\\Scripts\\python.exe src\\gold_load.py --memory-limit 4GB --threads 4   (đã tắt Docker và Power BI)
Tùy chọn:
  --sample N        chỉ đọc N file Parquet TRẢI ĐỀU theo thời gian (gồm file đầu và file gần nhất; in danh sách file và số dòng identified);
                    đối chiếu với đúng phần đã đọc; KHÔNG đổi tên sang gold. Kiểm tra bất biến Silver (comparison_key duy nhất...) vẫn chạy trên TOÀN BỘ Silver
  --memory-limit X  giới hạn bộ nhớ DuckDB (mặc định $GOLD_MEMORY_LIMIT hoặc 1GB)
  --threads N       số luồng DuckDB (mặc định $GOLD_THREADS hoặc 2)
  --batch-files N   số file Parquet mỗi lô khi nạp fact (mặc định $GOLD_BATCH_FILES hoặc 20)
  --no-swap         dựng + đối chiếu (chế độ đầy đủ) nhưng không đổi tên schema
  --silver-run ID   run Silver phải có (và chỉ có); bỏ qua = tự lấy run duy nhất trong Silver (nhiều run thì dừng); --env-file đường_dẫn
"""
import argparse
import csv
import json
import os
import re
import shutil
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from project_paths import project_root

import duckdb
import pyarrow as pa

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

EXPECTED_RUN = "20261031_222552_210629"      # run Silver đã đóng mà số kỳ vọng thiết kế bên dưới áp dụng (không còn là mặc định của --silver-run)
# Số kỳ vọng của thiết kế (docs/gold_design.md), chỉ áp dụng khi nạp ĐỦ Silver của run này
DESIGN_FACT_ROWS = 1_001_706
DESIGN_PRODUCT_ROWS = 222_665
GENERIC_MODEL_MIN_MANUFACTURERS = 3          # is_generic_model: model_loose xuất hiện với từ 3 hãng trở lên
ALIAS_RULE = "manufacturer_alias_v1"         # manufacturer_rule của Silver khi hãng được ghép qua alias duyệt
UNKNOWN = "Không xác định"                   # tên dòng khóa -1
DEFAULT_MEMORY_LIMIT = "1GB"                 # an toàn cho sandbox (WSL giới hạn 4GB); lượt đầy đủ trên Windows: --memory-limit 4GB
DEFAULT_THREADS = 2                          # lượt đầy đủ trên Windows: --threads 4
DEFAULT_BATCH_FILES = 20                     # ~110.000 dòng mỗi lô với Silver đã đóng
PRODUCT_CHUNK_ROWS = 50_000                  # dim_san_pham được dựng và đẩy theo từng phần ngần này dòng

ROOT = project_root()
SILVER_DIR = ROOT / "data/silver/equipments"
PROVINCE_CSV = ROOT / "config/reference/tinh_cu_moi.csv"
SCHEMA_SQL = ROOT / "sql/gold/01_schema.sql"
REPORT_DIR = ROOT / "reports/gold_load"
VN_TZ = timezone(timedelta(hours=7))

SILVER_COLUMNS = ("source_id, tender_code, buyer_code, buyer_name_raw, equipment_name_raw, model_raw, manufacturer_raw, "
                  "manufacturer_key, manufacturer_status, manufacturer_rule, origin_standard, quantity, unit_price, unit_compare, "
                  "base_unit, base_factor, price_per_base_unit, comparison_key, model_loose, identity_tier, product_group_l1, "
                  "product_group_l2, published_date, decision_date, supplier_codes_raw, supplier_names_raw, locations_raw")


# ============================ Hàm thuần (có test: tests/test_gold_load.py) ============================

def parse_json_list(raw):
    """Chuỗi JSON dạng mảng -> list; NULL/rỗng/không hợp lệ/không phải mảng -> []."""
    if raw is None or not str(raw).strip():
        return []
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        return []
    return value if isinstance(value, list) else []


def split_supplier(codes_raw, names_raw):
    """Nhà thầu của một dòng: lấy PHẦN TỬ DUY NHẤT của supplier_codes_raw và supplier_names_raw (D3: nguồn chỉ có 1 mã).

    Trả về (code, name, status):
      ok            : đúng 1 mã và đúng 1 tên
      name_missing  : đúng 1 mã nhưng không có đúng 1 tên (giữ mã, tên None)
      missing       : không có mã
      multiple      : từ 2 mã trở lên (không chọn bừa: code None) -> gold_load sẽ báo trong đối chiếu
    """
    codes = [str(c).strip() for c in parse_json_list(codes_raw) if c is not None and str(c).strip()]
    names = [str(n).strip() for n in parse_json_list(names_raw) if n is not None and str(n).strip()]
    if not codes:
        return None, None, "missing"
    if len(codes) > 1:
        return None, None, "multiple"
    if len(names) != 1:
        return codes[0], None, "name_missing"
    return codes[0], names[0], "ok"


def parse_locations(raw):
    """locations_raw -> danh sách (provCode, provName) theo thứ tự trong nguồn; phần tử thiếu provCode bị bỏ."""
    out = []
    for element in parse_json_list(raw):
        if isinstance(element, dict) and element.get("provCode") not in (None, ""):
            out.append((str(element["provCode"]).strip(), str(element.get("provName") or "").strip()))
    return out


def province_summary(raw, code_to_new):
    """Tỉnh của một dòng: tỉnh ĐẦU TIÊN trong locations_raw, quy về tên tỉnh mới qua code_to_new (mã nguồn -> tên mới hoặc None).

    n_provinces = số tỉnh phân biệt SAU KHI quy về tỉnh mới (mã chưa ánh xạ tính riêng theo mã) -> nhieu_tinh khi >= 2.
    Trả về dict: first_code, first_new (None nếu không có địa điểm hoặc mã chưa ánh xạ), n_provinces, unmapped_codes.
    """
    locations = parse_locations(raw)
    if not locations:
        return {"first_code": None, "first_new": None, "n_provinces": 0, "unmapped_codes": []}
    labels, unmapped = [], []
    for code, _name in locations:
        new = code_to_new.get(code)
        if new is None:
            unmapped.append(code)
            labels.append("?" + code)
        else:
            labels.append(new)
    first_code = locations[0][0]
    return {"first_code": first_code, "first_new": code_to_new.get(first_code),
            "n_provinces": len(set(labels)), "unmapped_codes": sorted(set(unmapped))}


def base_key(manufacturer_key, model_loose, base_unit):
    """D7: base_key = hãng | model_loose | base_unit; thiếu một thành phần (vd đơn vị không quy đổi được) -> None (rỗng)."""
    parts = [manufacturer_key, model_loose, base_unit]
    if any(p is None or not str(p).strip() for p in parts):
        return None
    return "|".join(str(p) for p in parts)


def is_generic_model(manufacturer_count, threshold=GENERIC_MODEL_MIN_MANUFACTURERS):
    """model_loose dùng chung: xuất hiện với từ `threshold` hãng khác nhau trở lên."""
    return manufacturer_count is not None and manufacturer_count >= threshold


def load_province_map(path):
    """Đọc config/reference/tinh_cu_moi.csv.

    Trả về (code_to_new, new_provinces):
      code_to_new   : mã nguồn -> tên tỉnh mới (None nếu cột ten_tinh_moi để trống = chưa xác định)
      new_provinces : {tên mới: {"ma_tinh", "loai"}}; ma_tinh của tỉnh thường = mã 2 chữ số (hệ mới), của mã đặc biệt = mã nguồn
    """
    code_to_new, info = {}, {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            code = row["ma_nguon"].strip()
            new = (row["ten_tinh_moi"] or "").strip() or None
            if code in code_to_new and code_to_new[code] != new:
                raise ValueError(f"mã nguồn {code} ánh xạ sang nhiều tỉnh mới: {code_to_new[code]!r} và {new!r}")
            code_to_new[code] = new
            if new:
                entry = info.setdefault(new, {"loai": row["loai"].strip(), "ma_hai_chu_so": None, "ma_dac_biet": None})
                if entry["loai"] != row["loai"].strip():
                    raise ValueError(f"{new}: nhiều giá trị loai")
                if entry["loai"] == "tinh" and len(code) == 2:
                    if entry["ma_hai_chu_so"] not in (None, code):
                        raise ValueError(f"{new}: nhiều mã 2 chữ số")
                    entry["ma_hai_chu_so"] = code
                elif entry["loai"] != "tinh":
                    entry["ma_dac_biet"] = code
    new_provinces = {}
    for name, e in info.items():
        ma = e["ma_hai_chu_so"] if e["loai"] == "tinh" else e["ma_dac_biet"]
        if not ma:
            raise ValueError(f"{name}: không có mã 2 chữ số (hệ mới) trong bảng ánh xạ")
        new_provinces[name] = {"ma_tinh": ma, "loai": e["loai"]}
    return code_to_new, new_provinces


def split_schema_sql(text):
    """Tách file DDL thành (các câu trước '@after_load', các câu sau). Bỏ dòng chú thích '--'."""
    marker = "-- @after_load"
    before, _, after = text.partition(marker)

    def statements(block):
        body = "\n".join(l for l in block.splitlines() if not l.strip().startswith("--"))
        return [s.strip() for s in re.split(r";\s*(?:\n|$)", body) if s.strip()]

    return statements(before), statements(after)


def chunk_order_key(path):
    """Khóa sắp xếp file Silver theo thứ tự chunk: (ngày đầu, ngày cuối) trong tên 'equipments_<từ>_<đến>.parquet'.

    Sắp xếp theo tên thư mục sẽ sai ('month_10' đứng trước 'month_2'), nên đọc ngày từ tên file; tên lạ xếp cuối theo tên."""
    m = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})", Path(path).name)
    return (0, m.group(1), m.group(2), "") if m else (1, "", "", Path(path).name)


def spread_indices(total, n):
    """n chỉ số TRẢI ĐỀU trong [0, total) theo thứ tự thời gian, gồm chỉ số đầu (0) và cuối (total - 1) khi n >= 2.
    n = 1 -> chỉ file gần nhất (chỉ số cuối). n >= total -> tất cả. Làm tròn nửa lên bằng số nguyên (xác định, không phụ thuộc float)."""
    if n < 1:
        raise ValueError("--sample phải >= 1")
    if n >= total:
        return list(range(total))
    if n == 1:
        return [total - 1]
    return [(2 * i * (total - 1) + (n - 1)) // (2 * (n - 1)) for i in range(n)]


def select_silver_files(silver_dir, sample=None):
    """Danh sách file Parquet Silver theo thứ tự chunk; sample=N -> N file trải đều theo thời gian, gồm file gần nhất.

    Lý do: nguồn chỉ có hãng từ 2024-10 nên N file ĐẦU (2023) không có dòng identified nào và không kiểm được dim_san_pham."""
    files = sorted(Path(silver_dir).rglob("*.parquet"), key=chunk_order_key)
    if sample is not None:
        files = [files[i] for i in spread_indices(len(files), sample)]
    return files


def valid_memory_limit(text):
    """'3GB', '2048MB', '1.5GiB' -> chuỗi hợp lệ cho DuckDB; sai định dạng -> ValueError (tránh chèn SQL tùy ý)."""
    value = str(text).strip()
    if not re.fullmatch(r"\d+(\.\d+)?\s*(KB|MB|GB|TB|KiB|MiB|GiB|TiB)", value, flags=re.IGNORECASE):
        raise ValueError(f"memory_limit không hợp lệ: {text!r} (ví dụ 3GB, 2048MB)")
    return value


def peak_rss_mb():
    """RAM đỉnh của tiến trình (MB), gồm cả bộ nhớ DuckDB trong cùng tiến trình. Linux/macOS: getrusage; Windows: PeakWorkingSetSize.
    Trả về None nếu không đo được."""
    try:
        import resource
        value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(value / (1024 * 1024) if sys.platform == "darwin" else value / 1024, 1)
    except ImportError:
        pass
    try:                                           # Windows (chưa kiểm trên Windows thật)
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                        ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                        ("PeakPagefileUsage", ctypes.c_size_t)]

        kernel32, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        if not psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
            return None
        return round(counters.PeakWorkingSetSize / (1024 * 1024), 1)
    except Exception:                              # noqa: BLE001
        return None


# ============================ Hạ tầng: .env, kết nối, tiện ích ============================

def read_env_file(path):
    values = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        values[key.strip()] = value
    return values


def libpq_quote(value):
    return "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"


class Masker:
    """Che mật khẩu trong mọi thông báo (thông báo lỗi của extension chứa nguyên chuỗi kết nối)."""

    def __init__(self, secret):
        escaped = secret.replace("\\", "\\\\").replace("'", "\\'")
        self.forms = sorted({f for f in (secret, escaped, escaped.replace("'", "''")) if f}, key=len, reverse=True)

    def __call__(self, text):
        text = str(text)
        for form in self.forms:
            text = text.replace(form, "***")
        return text


def sql_literal(text):
    return "'" + str(text).replace("'", "''") + "'"


class Pg:
    """Bọc kết nối DuckDB đã ATTACH PostgreSQL dưới tên `pg`."""

    def __init__(self, con):
        self.con = con

    def execute(self, sql):
        self.con.execute(f"CALL postgres_execute('pg', {sql_literal(sql)})")

    def query(self, sql):
        return self.con.execute(f"SELECT * FROM postgres_query('pg', {sql_literal(sql)})").fetchall()

    def scalar(self, sql):
        return self.query(sql)[0][0]


class Timer:
    """Đo thời gian và RAM đỉnh (tích lũy) của từng bước."""

    def __init__(self):
        self.steps = []

    @contextmanager
    def step(self, name):
        started = time.perf_counter()
        print(f"[...] {name}", flush=True)
        try:
            yield
        finally:
            seconds = round(time.perf_counter() - started, 2)
            peak = peak_rss_mb()
            self.steps.append({"step": name, "seconds": seconds, "peak_rss_mb_so_far": peak})
            print(f"[{seconds:>7.1f}s | RAM đỉnh {peak if peak is not None else '?'} MB] {name}", flush=True)


def duckdb_memory_mb(con):
    try:
        return round(con.execute("select coalesce(sum(memory_usage_bytes), 0) from duckdb_memory()").fetchone()[0] / (1024 * 1024), 1)
    except Exception:                              # noqa: BLE001
        return None


def mode_sql(src, key, value, where="true"):
    """SQL chọn giá trị `value` xuất hiện nhiều nhất theo `key` (hòa thì lấy giá trị nhỏ nhất theo thứ tự chữ), bỏ NULL/rỗng."""
    return f"""
      select {key} as k, {value} as v from (
        select {key}, {value}, row_number() over (partition by {key} order by count(*) desc, {value}) rn
        from {src} where {where} and {key} is not null and {value} is not null and trim({value}) <> ''
        group by {key}, {value}) where rn = 1"""


# ============================ Dựng Gold ============================

def make_silver_view(con, name, files):
    """View `name` trên danh sách file Parquet, chỉ các cột Gold cần (đọc thẳng từ đĩa, không nạp vào RAM Python)."""
    paths = ", ".join(sql_literal(Path(f).as_posix()) for f in files)
    con.execute(f"create or replace view {name} as select {SILVER_COLUMNS} from read_parquet([{paths}], union_by_name=true)")


def resolve_silver_run(runs, requested=None):
    """Run Silver dùng để nạp. `runs` = các transform_run_id khác nhau tìm thấy trong MỌI file Silver.

    - Có `requested` (--silver-run): Silver phải chỉ có đúng run đó, sai thì dừng.
    - Không có `requested`: tự lấy run duy nhất; không có run nào hoặc có nhiều hơn một run (Silver lẫn nhiều lần chạy) thì dừng, báo rõ.
    """
    runs = sorted(r for r in runs if r is not None)
    if requested is not None:
        if runs != [requested]:
            raise SystemExit(f"DỪNG: Silver không chỉ có run {requested}: {runs}")
        return requested
    if not runs:
        raise SystemExit("DỪNG: không xác định được run Silver (cột transform_run_id rỗng trong mọi file)")
    if len(runs) > 1:
        raise SystemExit(f"DỪNG: Silver có {len(runs)} run lẫn nhau: {runs}. Mỗi lượt nạp chỉ được dùng đúng một run; "
                         "chạy lại Silver cho cả bộ file hoặc truyền --silver-run <id> (khi đó vẫn phải chỉ còn đúng run đó).")
    return runs[0]


def silver_invariant_checks(con, view="silver_all", examples=3):
    """Kiểm tra bất biến của Silver bằng các truy vấn GỘP (rẻ), chạy trên TOÀN BỘ Silver kể cả khi --sample.

    Trả về list {name, ok, value, expected, examples}. `view` phải có: source_id, comparison_key, manufacturer_key, model_loose,
    unit_compare, base_unit, base_factor, identity_tier. Lỗi đã gặp: bước A đổi unit_compare nhưng base_unit giữ đơn vị cũ nên một
    comparison_key có hai base_unit (gold_load đầy đủ 15/11 dừng; --sample N đầu không thấy vì không có dòng identified)."""
    ident = f"{view} where identity_tier = 'identified'"
    one = lambda sql: con.execute(sql).fetchone()
    checks = []

    def add(name, value, example_sql=None, expected=0):
        ex = [r[0] for r in con.execute(example_sql).fetchall()] if example_sql and value != expected else []
        checks.append({"name": name, "ok": value == expected, "value": value, "expected": expected, "examples": ex})

    key_cols = {"manufacturer_key": "hãng", "model_loose": "model_loose", "unit_compare": "unit_compare", "base_unit": "base_unit"}
    having = " or ".join(f"count(distinct coalesce({c}, '')) > 1" for c in key_cols)
    grouped = f"select comparison_key from {ident} group by 1 having {having}"
    add("mỗi comparison_key (identified) có đúng 1 hãng, 1 model_loose, 1 unit_compare, 1 base_unit",
        one(f"select count(*) from ({grouped})")[0], f"select comparison_key from ({grouped}) order by 1 limit {examples}")
    for col, label in key_cols.items():
        g = f"select comparison_key from {ident} group by 1 having count(distinct coalesce({col}, '')) > 1"
        add(f"  - số comparison_key có hơn 1 {label}", one(f"select count(*) from ({g})")[0])
    bad_ck = f"{ident} and (comparison_key is null or comparison_key <> manufacturer_key || '|' || model_loose || '|' || unit_compare)"
    add("comparison_key = hãng|model_loose|unit_compare ở mọi dòng identified", one(f"select count(*) from {bad_ck}")[0],
        f"select comparison_key from {bad_ck} limit {examples}")
    add("dòng không identified có comparison_key", one(f"select count(*) from {view} where identity_tier <> 'identified' and comparison_key is not null")[0])
    bad_base = f"{ident} and (base_unit is null or trim(base_unit) = '' or base_factor is null or base_factor <= 0)"
    add("dòng identified thiếu base_unit hoặc base_factor <= 0", one(f"select count(*) from {bad_base}")[0],
        f"select comparison_key from {bad_base} limit {examples}")
    n, n_ids = one(f"select count(*), count(distinct source_id) from {view}")
    add("source_id không trùng trong toàn bộ Silver (số dòng - số source_id phân biệt)", n - n_ids)
    return checks


def run_silver_invariants(con, all_files):
    """Dựng view trên MỌI file Silver rồi chạy `silver_invariant_checks`; sai thì DỪNG (SystemExit) kèm ví dụ."""
    make_silver_view(con, "silver_all", all_files)
    checks = silver_invariant_checks(con)
    for c in checks:
        print(f"  [{'OK ' if c['ok'] else 'LỖI'}] {c['name']}: {c['value']:,}" + ("" if c["ok"] else f" (kỳ vọng {c['expected']}) vd {c['examples']}"))
    failed = [c for c in checks if not c["ok"] and not c["name"].startswith("  -")]
    if failed:
        raise SystemExit("DỪNG: Silver vi phạm bất biến (" + "; ".join(f"{c['name']}: {c['value']} vd {c['examples']}" for c in failed) +
                         "). Sửa Silver rồi chạy lại; không nạp Gold từ Silver này.")
    return checks


def check_silver_run(con, all_files, silver_run=None):
    """MỌI file Silver (kể cả khi --sample) phải chỉ có đúng một run; trả về run đó (tự lấy nếu silver_run là None)."""
    paths = ", ".join(sql_literal(Path(f).as_posix()) for f in all_files)
    runs = [r[0] for r in con.execute(f"select distinct transform_run_id from read_parquet([{paths}], union_by_name=true)").fetchall()]
    return resolve_silver_run(runs, silver_run)


def build_lookups(con, code_to_new):
    """Áp hàm thuần lên các chuỗi JSON PHÂN BIỆT (vài nghìn, kèm số dòng) rồi nối ngược bằng SQL."""
    sup_rows = con.execute("select supplier_codes_raw, supplier_names_raw, count(*) from silver group by 1, 2").fetchall()
    sup = [(c, n, k, *split_supplier(c, n)) for c, n, k in sup_rows]
    con.register("sup_arrow", pa.table({"codes_raw": [r[0] for r in sup], "names_raw": [r[1] for r in sup],
                                        "n": pa.array([r[2] for r in sup], type=pa.int64()),
                                        "code": [r[3] for r in sup], "name": [r[4] for r in sup], "status": [r[5] for r in sup]}))
    con.execute("create table sup_lookup as select * from sup_arrow")
    supplier_status = {}
    for r in sup:
        supplier_status[r[5]] = supplier_status.get(r[5], 0) + r[2]

    loc_rows = con.execute("select locations_raw, count(*) from silver group by 1").fetchall()
    summaries = [(raw, n, province_summary(raw, code_to_new)) for raw, n in loc_rows]
    con.register("loc_arrow", pa.table({
        "locations_raw": [r for r, _, _ in summaries],
        "first_code": [s["first_code"] for _, _, s in summaries],
        "first_new": [s["first_new"] for _, _, s in summaries],
        "n_provinces": pa.array([s["n_provinces"] for _, _, s in summaries], type=pa.int32())}))
    con.execute("create table loc_lookup as select * from loc_arrow")
    unmapped, no_location, first_unmapped, nhieu_tinh = {}, 0, 0, 0
    for _raw, n, s in summaries:
        for code in s["unmapped_codes"]:
            unmapped[code] = unmapped.get(code, 0) + n
        if s["first_code"] is None:
            no_location += n
        elif s["first_new"] is None:
            first_unmapped += n
        if s["n_provinces"] >= 2:
            nhieu_tinh += n
    return {"supplier_status": supplier_status,
            "locations": {"unmapped_codes_rows": unmapped, "no_location_rows": no_location,
                          "first_province_unmapped_rows": first_unmapped, "nhieu_tinh_rows": nhieu_tinh}}


def build_dimensions(con, new_provinces):
    q = con.execute
    # --- dim_thoi_gian: lịch liên tục từ ngày đăng nhỏ nhất đến lớn nhất ---
    q("""create table d_time as
         select cast(strftime(d, '%Y%m%d') as integer) date_key, cast(d as date) ngay, cast(month(d) as smallint) thang,
                cast(quarter(d) as smallint) quy, cast(year(d) as smallint) nam, strftime(d, '%Y-%m') nam_thang
         from (select min(published_date) lo, max(published_date) hi from silver) r,
              generate_series(r.lo, r.hi, interval 1 day) t(d)
         union all select -1, null, null, null, null, null""")
    # --- dim_don_vi_mua ---
    q(f"""create table d_buyer as
          with names as ({mode_sql('silver', 'buyer_code', 'buyer_name_raw')}),
               codes as (select distinct buyer_code from silver where buyer_code is not null and trim(buyer_code) <> '')
          select cast(row_number() over (order by c.buyer_code) as integer) buyer_key, c.buyer_code ma_cdt,
                 coalesce(n.v, c.buyer_code) ten_don_vi
          from codes c left join names n on n.k = c.buyer_code
          union all select -1, null, '{UNKNOWN}'""")
    # --- dim_hang: chỉ manufacturer_key trạng thái accepted (đúng định nghĩa 21.431 của thiết kế) ---
    acc = "manufacturer_status = 'accepted'"
    q(f"""create table d_hang as
          with names as ({mode_sql('silver', 'manufacturer_key', 'manufacturer_raw', acc)}),
               agg as (select manufacturer_key, count(distinct manufacturer_raw) so_cach, bool_or(manufacturer_rule = '{ALIAS_RULE}') co_alias
                       from silver where {acc} and manufacturer_key is not null group by 1)
          select cast(row_number() over (order by a.manufacturer_key) as integer) manufacturer_id, a.manufacturer_key,
                 coalesce(n.v, a.manufacturer_key) ten_hien_thi, cast(a.so_cach as integer) so_cach_ghi_goc, a.co_alias
          from agg a left join names n on n.k = a.manufacturer_key
          union all select -1, null, '{UNKNOWN}', null, null""")
    # --- dim_nhom_hang ---
    q(f"""create table d_group as
          select cast(row_number() over (order by product_group_l1, product_group_l2) as integer) group_key,
                 product_group_l1 nhom_cap_1, product_group_l2 nhom_cap_2,
                 case when regexp_matches(product_group_l2, '^N0[1-9]$') then product_group_l2 end ma_nhom_phu_luc
          from (select distinct product_group_l1, product_group_l2 from silver
                where product_group_l1 is not null and product_group_l2 is not null)
          union all select -1, '{UNKNOWN}', '{UNKNOWN}', null""")
    # --- dim_xuat_xu ---
    q(f"""create table d_origin as
          select cast(row_number() over (order by origin_standard) as integer) origin_key, origin_standard,
                 origin_standard ten_nuoc, 'da_chuan_hoa' trang_thai
          from (select distinct origin_standard from silver where origin_standard is not null and trim(origin_standard) <> '')
          union all select -1, null, '{UNKNOWN}', 'chua_xac_dinh'""")
    # --- dim_nha_thau (mã và tên do hàm split_supplier cho; tên = cách ghi phổ biến nhất theo số dòng) ---
    q(f"""create table d_contractor as
          with agg as (select code, name, sum(n) c from sup_lookup where code is not null and name is not null and trim(name) <> ''
                       group by 1, 2),
               best as (select code, name from (select *, row_number() over (partition by code order by c desc, name) rn from agg) where rn = 1),
               codes as (select distinct code from sup_lookup where code is not null)
          select cast(row_number() over (order by c.code) as integer) contractor_key, c.code ma_nha_thau, coalesce(b.name, c.code) ten_nha_thau
          from codes c left join best b on b.code = c.code
          union all select -1, null, '{UNKNOWN}'""")
    # --- dim_tinh: từ bảng ánh xạ (34 tỉnh mới + 2 dòng đặc biệt) ---
    q("create table d_tinh(province_key integer, ma_tinh varchar, ten_tinh varchar, loai varchar)")
    q("insert into d_tinh values (-1, null, ?, null)", [UNKNOWN])
    for i, (name, info) in enumerate(sorted(new_provinces.items(), key=lambda kv: kv[1]["ma_tinh"]), start=1):
        q("insert into d_tinh values (?, ?, ?, ?)", [i, info["ma_tinh"], name, info["loai"]])
    build_products(con)


def build_products(con):
    """dim_san_pham: 1 dòng/comparison_key (chỉ identified). Dựng và đẩy THEO PHẦN (PRODUCT_CHUNK_ROWS dòng) để Python
    không giữ cả 222.665 dòng; base_key và is_generic_model do hàm thuần tính."""
    con.execute(f"""create table d_product(product_key integer, comparison_key varchar, manufacturer_key varchar, ten_hang varchar,
        model_loose varchar, unit_compare varchar, base_unit varchar, base_key varchar, ten_thiet_bi varchar, model_goc varchar,
        is_generic_model boolean)""")
    cursor = con.cursor()                         # kết nối phụ để đọc dần kết quả trong lúc con ghi bảng
    cursor.execute(f"""
        with names_t as ({mode_sql('silver', 'comparison_key', 'equipment_name_raw', "identity_tier = 'identified'")}),
             names_m as ({mode_sql('silver', 'comparison_key', 'model_raw', "identity_tier = 'identified'")}),
             nmk as (select model_loose, count(distinct manufacturer_key) n from silver where identity_tier = 'identified' group by 1),
             p as (select comparison_key, any_value(manufacturer_key) mk, any_value(model_loose) ml, any_value(unit_compare) uc,
                          any_value(base_unit) bu, count(distinct manufacturer_key) c_mk, count(distinct model_loose) c_ml,
                          count(distinct unit_compare) c_uc, count(distinct coalesce(base_unit, '')) c_bu
                   from silver where identity_tier = 'identified' group by 1)
        select p.comparison_key, p.mk, h.ten_hien_thi, p.ml, p.uc, p.bu, t.v, m.v, nmk.n, p.c_mk, p.c_ml, p.c_uc, p.c_bu
        from p left join d_hang h on h.manufacturer_key = p.mk
               left join names_t t on t.k = p.comparison_key left join names_m m on m.k = p.comparison_key
               left join nmk on nmk.model_loose = p.ml
        order by p.comparison_key""")
    key = 0
    while True:
        rows = cursor.fetchmany(PRODUCT_CHUNK_ROWS)
        if not rows:
            break
        bad = [r[0] for r in rows if (r[9], r[10], r[11], r[12]) != (1, 1, 1, 1)]
        if bad:
            raise SystemExit(f"DỪNG: comparison_key có hãng/model_loose/unit_compare/base_unit không duy nhất, vd {bad[:3]}")
        cols = list(zip(*rows))
        tbl = pa.table({
            "product_key": pa.array(range(key + 1, key + len(rows) + 1), type=pa.int32()),
            "comparison_key": list(cols[0]), "manufacturer_key": list(cols[1]), "ten_hang": list(cols[2]),
            "model_loose": list(cols[3]), "unit_compare": list(cols[4]), "base_unit": list(cols[5]),
            "base_key": [base_key(r[1], r[3], r[5]) for r in rows],
            "ten_thiet_bi": list(cols[6]), "model_goc": list(cols[7]),
            "is_generic_model": [is_generic_model(r[8]) for r in rows]})
        con.register("prod_chunk", tbl)
        con.execute("insert into d_product select * from prod_chunk")
        con.unregister("prod_chunk")
        key += len(rows)
    cursor.close()
    con.execute(f"insert into d_product values (-1, null, null, '{UNKNOWN}', null, null, null, null, '{UNKNOWN}', null, null)")


DIM_TABLES = [("d_time", "dim_thoi_gian"), ("d_buyer", "dim_don_vi_mua"), ("d_hang", "dim_hang"), ("d_group", "dim_nhom_hang"),
              ("d_origin", "dim_xuat_xu"), ("d_contractor", "dim_nha_thau"), ("d_tinh", "dim_tinh"), ("d_product", "dim_san_pham")]
FACT_COLUMNS = ("fact_id, source_id, date_key, buyer_key, product_key, manufacturer_id, group_key, origin_key, contractor_key, province_key, "
                "nhieu_tinh, ma_tbmt, decision_date, so_luong, don_gia, base_unit, base_factor, gia_don_vi_goc, so_luong_goc, identity_tier")
FACT_BATCH_DDL = """CREATE TABLE gold_staging._fact_batch (
    fact_id bigint, source_id text, date_key integer, buyer_key integer, product_key integer, manufacturer_id integer,
    group_key integer, origin_key integer, contractor_key integer, province_key integer, nhieu_tinh boolean, ma_tbmt text,
    decision_date date, so_luong numeric(38,15), don_gia numeric(38,15), base_unit text, base_factor bigint,
    gia_don_vi_goc numeric(38,15), so_luong_goc numeric(38,15), identity_tier text, dv_chuan_hoa boolean)"""


def fact_batch_select(fact_id_offset):
    """SELECT dựng các dòng fact của view `silver_batch` (một lô file), tra khóa ngoại trong các bảng chiều d_*.
    fact_id = fact_id_offset + thứ tự theo source_id trong lô (duy nhất, ổn định nếu Silver và lô không đổi)."""
    return f"""
      select {fact_id_offset} + row_number() over (order by s.source_id) fact_id, s.source_id,
             coalesce(t.date_key, -1) date_key, coalesce(b.buyer_key, -1) buyer_key, coalesce(p.product_key, -1) product_key,
             coalesce(h.manufacturer_id, -1) manufacturer_id, coalesce(g.group_key, -1) group_key,
             coalesce(o.origin_key, -1) origin_key, coalesce(c.contractor_key, -1) contractor_key,
             coalesce(tn.province_key, -1) province_key, coalesce(l.n_provinces, 0) >= 2 nhieu_tinh,
             s.tender_code ma_tbmt, s.decision_date, s.quantity so_luong, s.unit_price don_gia,
             s.base_unit, s.base_factor, s.price_per_base_unit gia_don_vi_goc,
             case when s.base_factor is not null and s.quantity is not null then s.quantity * s.base_factor end so_luong_goc,
             s.identity_tier, s.unit_compare is not null dv_chuan_hoa
      from silver_batch s
      left join d_time t on t.date_key = cast(strftime(s.published_date, '%Y%m%d') as integer)
      left join d_buyer b on b.ma_cdt = s.buyer_code
      left join d_product p on p.comparison_key = s.comparison_key and s.identity_tier = 'identified'
      left join d_hang h on h.manufacturer_key = s.manufacturer_key and s.manufacturer_status = 'accepted'
      left join d_group g on g.nhom_cap_1 = s.product_group_l1 and g.nhom_cap_2 = s.product_group_l2
      left join d_origin o on o.origin_standard = s.origin_standard
      left join sup_lookup sl on sl.codes_raw is not distinct from s.supplier_codes_raw and sl.names_raw is not distinct from s.supplier_names_raw
      left join d_contractor c on c.ma_nha_thau = sl.code
      left join loc_lookup l on l.locations_raw is not distinct from s.locations_raw
      left join d_tinh tn on tn.ten_tinh = l.first_new"""


def write_to_postgres(con, pg, files, batch_files, timer):
    before, after = split_schema_sql(SCHEMA_SQL.read_text(encoding="utf-8"))
    with timer.step("PostgreSQL: tạo schema gold_staging (DDL)"):
        for statement in before:
            pg.execute(statement)
        pg.execute(FACT_BATCH_DDL)
    for local, remote in DIM_TABLES:
        with timer.step(f"PostgreSQL: nạp {remote}"):
            con.execute(f"INSERT INTO pg.gold_staging.{remote} SELECT * FROM {local}")
    n_batches = (len(files) + batch_files - 1) // batch_files
    loaded = 0
    batch_log = []
    for i in range(n_batches):
        part = files[i * batch_files:(i + 1) * batch_files]
        with timer.step(f"Fact lô {i + 1}/{n_batches} ({len(part)} file)"):
            make_silver_view(con, "silver_batch", part)
            expected = con.execute("select count(*) from silver_batch").fetchone()[0]
            if expected:
                con.execute(f"INSERT INTO pg.gold_staging._fact_batch SELECT * FROM ({fact_batch_select(loaded)})")
                got = pg.scalar("select count(*) from gold_staging._fact_batch")
                if got != expected:
                    raise SystemExit(f"DỪNG: lô {i + 1} có {expected} dòng Silver nhưng {got} dòng fact (join làm đổi số dòng)")
                # Nhân trong PostgreSQL (numeric chính xác): DuckDB DECIMAL(38,15) x DECIMAL(38,15) tràn ngay cả với giá trị nhỏ.
                pg.execute(f"""INSERT INTO gold_staging.fact_trung_thau ({FACT_COLUMNS}, gia_tri_uoc_tinh)
                               SELECT {FACT_COLUMNS},
                                      CASE WHEN dv_chuan_hoa AND so_luong > 0 AND don_gia > 0 THEN so_luong * don_gia END
                               FROM gold_staging._fact_batch""")
                pg.execute("TRUNCATE gold_staging._fact_batch")
            loaded += expected
            batch_log.append({"batch": i + 1, "files": len(part), "rows": expected})
    pg.execute("DROP TABLE gold_staging._fact_batch")
    # fact_id được cấp tường minh; đặt lại bộ đếm tự tăng cho khớp
    pg.execute(f"ALTER TABLE gold_staging.fact_trung_thau ALTER COLUMN fact_id RESTART WITH {loaded + 1}")
    with timer.step("PostgreSQL: tạo chỉ mục trên khóa ngoại của fact"):
        for statement in after:
            pg.execute(statement)
    return batch_log


# ============================ Đối chiếu ============================

def reconcile(con, pg, silver_run, n_silver, lookups, full_run):
    """Đối chiếu gold_staging với phần Silver đã đọc (view `silver`). full_run=True: thêm số kỳ vọng của thiết kế."""
    checks = []

    def check(name, expected, actual, note=""):
        ok = expected == actual
        checks.append({"name": name, "expected": str(expected), "actual": str(actual), "ok": ok, "note": note})
        print(f"  [{'OK ' if ok else 'LỖI'}] {name}: kỳ vọng {expected} | thực tế {actual}" + (f"  ({note})" if note else ""))

    # 1. fact
    n_fact, n_ids = pg.query("select count(*), count(distinct source_id) from gold_staging.fact_trung_thau")[0]
    check("số dòng fact = số dòng Silver đã đọc", n_silver, n_fact)
    check("mỗi source_id đúng 1 lần (distinct = số dòng fact)", n_fact, n_ids)
    # 2. tổng (so sánh chính xác bằng Decimal)
    s_q, s_p = con.execute("select sum(quantity), sum(unit_price) from silver").fetchone()
    # ::text vì DuckDB đọc numeric không giới hạn scale (kết quả sum) thành DOUBLE -> mất chính xác; đọc chuỗi rồi đổi sang Decimal
    g_q, g_p = pg.query("select sum(so_luong)::text, sum(don_gia)::text from gold_staging.fact_trung_thau")[0]
    check("tổng so_luong khớp Silver", Decimal(s_q or 0), Decimal(g_q or 0))
    check("tổng don_gia khớp Silver", Decimal(s_p or 0), Decimal(g_p or 0))
    for col, src in (("so_luong", "quantity"), ("don_gia", "unit_price")):
        s_n = con.execute(f"select count(*) from silver where {src} is null").fetchone()[0]
        g_n = pg.scalar(f"select count(*) from gold_staging.fact_trung_thau where {col} is null")
        check(f"số dòng {col} NULL khớp Silver", s_n, g_n)
    # 3. không FK NULL (cột NOT NULL đã chặn; kiểm lại bằng truy vấn)
    fks = ["date_key", "buyer_key", "product_key", "manufacturer_id", "group_key", "origin_key", "contractor_key", "province_key"]
    nulls = pg.query("select " + ", ".join(f"count(*) filter (where {c} is null)" for c in fks) + " from gold_staging.fact_trung_thau")[0]
    check("không có khóa ngoại NULL trong fact", [0] * len(fks), list(nulls))
    # 4. số dòng chiều
    dims = {remote: pg.scalar(f"select count(*) from gold_staging.{remote}") for _local, remote in DIM_TABLES}
    s_products = con.execute("select count(distinct comparison_key) from silver where identity_tier = 'identified'").fetchone()[0]
    check("dim_san_pham = số comparison_key (identified) trong Silver (+1 dòng khóa -1)", s_products + 1, dims["dim_san_pham"])
    check("dim_san_pham không có comparison_key trùng", dims["dim_san_pham"] - 1,
          pg.scalar("select count(distinct comparison_key) from gold_staging.dim_san_pham"))
    s_buyers = con.execute("select count(distinct buyer_code) from silver where buyer_code is not null").fetchone()[0]
    check("dim_don_vi_mua = số buyer_code phân biệt (+1 dòng khóa -1)", s_buyers + 1, dims["dim_don_vi_mua"])
    s_hang = con.execute("select count(distinct manufacturer_key) from silver where manufacturer_status = 'accepted'").fetchone()[0]
    check("dim_hang = số manufacturer_key accepted (+1 dòng khóa -1)", s_hang + 1, dims["dim_hang"])
    s_contr = con.execute("select count(distinct code) from sup_lookup where code is not null").fetchone()[0]
    check("dim_nha_thau = số mã nhà thầu phân biệt (+1 dòng khóa -1)", s_contr + 1, dims["dim_nha_thau"])
    check("không có dòng nhiều hơn 1 mã nhà thầu", 0, lookups["supplier_status"].get("multiple", 0))
    # 5. tỉnh
    loc = lookups["locations"]
    check("mọi mã tỉnh trong Silver ánh xạ được sang tỉnh mới", {}, loc["unmapped_codes_rows"],
          "mã chưa ánh xạ: số dòng chứa mã (xem reports/gold_prep/tinh_chua_xac_dinh.md)" if loc["unmapped_codes_rows"] else "")
    g_neg = pg.scalar("select count(*) from gold_staging.fact_trung_thau where province_key = -1")
    check("fact có province_key = -1 gồm đúng các dòng thiếu địa điểm (+ dòng có mã tỉnh đầu tiên chưa ánh xạ)",
          loc["no_location_rows"] + loc["first_province_unmapped_rows"], g_neg)
    g_multi = pg.scalar("select count(*) from gold_staging.fact_trung_thau where nhieu_tinh")
    check("số dòng nhieu_tinh khớp tính từ locations_raw", loc["nhieu_tinh_rows"], g_multi)
    # 6. giá trị ước tính và cờ giá
    expected_gt = con.execute("select count(*) from silver where unit_compare is not null and quantity > 0 and unit_price > 0").fetchone()[0]
    check("gia_tri_uoc_tinh có đúng ở các dòng đủ điều kiện (đơn vị chuẩn hóa, cả hai > 0)", expected_gt,
          pg.scalar("select count(*) from gold_staging.fact_trung_thau where gia_tri_uoc_tinh is not null"))
    check("price_flag còn NULL (Tầng 3 làm sau)", 0, pg.scalar("select count(*) from gold_staging.fact_trung_thau where price_flag is not null"))
    # 7. số kỳ vọng của thiết kế (chỉ khi nạp đủ Silver của run đã đóng)
    if full_run and silver_run == EXPECTED_RUN:
        check("[thiết kế] số dòng fact", DESIGN_FACT_ROWS, n_fact)
        check("[thiết kế] số dòng dim_san_pham (không tính khóa -1)", DESIGN_PRODUCT_ROWS, dims["dim_san_pham"] - 1)
    minus = ["buyer_key", "product_key", "manufacturer_id", "group_key", "origin_key", "contractor_key", "province_key"]
    info = {
        "rows_per_dimension": dims,
        "fact_rows_with_key_minus_one": dict(zip(minus, pg.query("select " + ", ".join(f"count(*) filter (where {c} = -1)" for c in minus)
                                                                  + " from gold_staging.fact_trung_thau")[0])),
        "identity_tier": dict(pg.query("select identity_tier, count(*) from gold_staging.fact_trung_thau group by 1")),
        "is_generic_model_products": pg.scalar("select count(*) from gold_staging.dim_san_pham where is_generic_model"),
        "base_key_null_products": pg.scalar("select count(*) from gold_staging.dim_san_pham where base_key is null and product_key <> -1"),
        "supplier_status_rows": lookups["supplier_status"], "locations": loc,
    }
    return checks, info


def swap_schemas(con, pg):
    """Một giao dịch PostgreSQL: xóa gold cũ + đổi tên gold_staging -> gold. Lỗi ở câu nào cũng hoàn tác cả hai (đã thử trên schema tạm).

    postgres_execute chỉ nhận MỘT câu mỗi lần nên dùng giao dịch của DuckDB (ánh xạ sang giao dịch PostgreSQL)."""
    con.execute("BEGIN")
    try:
        pg.execute("DROP SCHEMA IF EXISTS gold CASCADE")
        pg.execute("ALTER SCHEMA gold_staging RENAME TO gold")
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise


# ============================ Điều phối ============================

def build_parser():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="Xem đầu file src/gold_load.py và docs/gold_setup.md.")
    ap.add_argument("--env-file", default=str(ROOT / ".env"))
    ap.add_argument("--silver-run", default=None, help="transform_run_id mà MỌI file Silver phải có (và chỉ có); bỏ qua = tự lấy run duy nhất trong Silver")
    ap.add_argument("--sample", type=int, default=None, metavar="N", help="chỉ đọc N file Parquet trải đều theo thời gian (gồm file gần nhất); không đổi tên sang gold")
    ap.add_argument("--memory-limit", default=os.environ.get("GOLD_MEMORY_LIMIT", DEFAULT_MEMORY_LIMIT))
    ap.add_argument("--threads", type=int, default=int(os.environ.get("GOLD_THREADS", DEFAULT_THREADS)))
    ap.add_argument("--batch-files", type=int, default=int(os.environ.get("GOLD_BATCH_FILES", DEFAULT_BATCH_FILES)))
    ap.add_argument("--no-swap", action="store_true", help="dựng + đối chiếu nhưng không đổi tên gold_staging -> gold")
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)

    started = datetime.now(VN_TZ)
    full_run = args.sample is None
    report = {"silver_run": args.silver_run, "silver_run_requested": args.silver_run is not None, "mode": "full" if full_run else f"sample_{args.sample}_files",
              "started_at": started.isoformat(timespec="seconds"), "status": "running", "swapped": False}
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORT_DIR / f"reconcile_{started.strftime('%Y%m%d_%H%M%S')}{'' if full_run else '_sample'}.json"
    timer = Timer()
    mask = Masker("")
    tmp_dir = tempfile.mkdtemp(prefix="gold_load_duckdb_")

    def save(status):
        report.update(status=status, finished_at=datetime.now(VN_TZ).isoformat(timespec="seconds"), timings=timer.steps,
                      peak_rss_mb=peak_rss_mb())
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        print(f"Báo cáo đối chiếu: {report_path}")

    try:
        env_path = Path(args.env_file)
        cfg = read_env_file(env_path) if env_path.exists() else {}
        missing = [k for k in ("PGDATABASE", "PGUSER", "PGPASSWORD") if not cfg.get(k)]
        if missing:
            raise SystemExit(f"DỪNG: thiếu {', '.join(missing)} trong {env_path} (xem .env.example)")
        host = os.environ.get("PGHOST") or cfg.get("PGHOST") or "localhost"
        port = os.environ.get("PGPORT") or cfg.get("PGPORT") or "5432"
        mask = Masker(cfg["PGPASSWORD"])
        memory_limit = valid_memory_limit(args.memory_limit)
        if args.threads < 1 or args.batch_files < 1:
            raise SystemExit("DỪNG: --threads và --batch-files phải >= 1")
        report.update(memory_limit=memory_limit, threads=args.threads, batch_files=args.batch_files)
        print(f"Chế độ: {report['mode']} | DuckDB memory_limit={memory_limit} threads={args.threads} | lô fact = {args.batch_files} file")
        print(f"PostgreSQL: host={host} port={port} dbname={cfg['PGDATABASE']} user={cfg['PGUSER']}")
        conninfo = " ".join([f"host={libpq_quote(host)}", f"port={libpq_quote(port)}", f"dbname={libpq_quote(cfg['PGDATABASE'])}",
                             f"user={libpq_quote(cfg['PGUSER'])}", f"password={libpq_quote(cfg['PGPASSWORD'])}", "connect_timeout=10"])
        code_to_new, new_provinces = load_province_map(PROVINCE_CSV)

        con = duckdb.connect()
        con.execute(f"SET memory_limit = {sql_literal(memory_limit)}")
        con.execute(f"SET threads = {int(args.threads)}")
        con.execute(f"SET temp_directory = {sql_literal(Path(tmp_dir).as_posix())}")
        con.execute("SET preserve_insertion_order = false")      # giảm bộ nhớ; thứ tự cần thiết đã có ORDER BY tường minh
        with timer.step("DuckDB: nạp extension postgres và ATTACH PostgreSQL"):
            con.execute("INSTALL postgres")
            con.execute("LOAD postgres")
            con.execute("ATTACH " + sql_literal(conninfo) + " AS pg (TYPE postgres)")
        pg = Pg(con)
        report["server_version"] = pg.scalar("select version()")
        print(report["server_version"])

        all_files = select_silver_files(SILVER_DIR)
        files = select_silver_files(SILVER_DIR, args.sample)
        if not all_files:
            raise SystemExit(f"DỪNG: không có file Parquet trong {SILVER_DIR}")
        with timer.step("Silver: kiểm tra mọi file chỉ có đúng một run (trùng --silver-run nếu có truyền)"):
            args.silver_run = check_silver_run(con, all_files, args.silver_run)
        report["silver_run"] = args.silver_run
        print(f"Run Silver: {args.silver_run}" + ("" if report.get("silver_run_requested") else " (tự lấy: run duy nhất trong Silver)"))
        print(f"Kiểm tra bất biến Silver trên TOÀN BỘ {len(all_files)} file (kể cả khi --sample):")
        with timer.step("Silver: kiểm tra bất biến trên toàn bộ file (truy vấn gộp)"):
            report["silver_invariants"] = run_silver_invariants(con, all_files)
        with timer.step(f"Silver: mở {len(files)}/{len(all_files)} file (view, không nạp vào RAM)"):
            make_silver_view(con, "silver", files)
            n_silver, n_ids = con.execute("select count(*), count(distinct source_id) from silver").fetchone()
            if n_silver != n_ids:
                raise SystemExit(f"DỪNG: source_id trùng trong Silver ({n_silver} dòng, {n_ids} source_id)")
        report.update(silver_rows=n_silver, silver_files_read=len(files), silver_files_total=len(all_files),
                      first_file=files[0].name, last_file=files[-1].name)
        print(f"Silver: {n_silver:,} dòng từ {len(files)} file ({files[0].name} -> {files[-1].name})")
        if not full_run:
            n_ident = con.execute("select count(*) from silver where identity_tier = 'identified'").fetchone()[0]
            report.update(sample_files=[f.name for f in files], sample_identified_rows=n_ident)
            print(f"Mẫu --sample {args.sample}: {len(files)} file trải đều theo thời gian, {n_ident:,} dòng identified trong mẫu. File được chọn:")
            for f in files:
                print(f"  {f.name}")
            if n_ident == 0:
                print("CẢNH BÁO: mẫu không có dòng identified nào nên dim_san_pham rỗng; hãy tăng N hoặc chọn mẫu khác.")
        with timer.step("Dựng bảng tra nhà thầu và địa điểm (hàm split_supplier, province_summary)"):
            lookups = build_lookups(con, code_to_new)
        with timer.step("Dựng 8 bảng chiều trong DuckDB"):
            build_dimensions(con, new_provinces)
        report["batch_log"] = write_to_postgres(con, pg, files, args.batch_files, timer)

        print("Đối chiếu:")
        with timer.step("Đối chiếu Silver <-> gold_staging"):
            checks, info = reconcile(con, pg, args.silver_run, n_silver, lookups, full_run)
        report.update(checks=checks, info=info, duckdb_memory_mb_at_end=duckdb_memory_mb(con))
        failed = [c for c in checks if not c["ok"]]
        if failed:
            print(f"\nĐỐI CHIẾU KHÔNG ĐẠT ({len(failed)}/{len(checks)} điều kiện): không đổi tên schema, giữ nguyên gold cũ. "
                  "gold_staging được giữ lại để xem.")
            report["failed_checks"] = [c["name"] for c in failed]
            save("reconcile_failed" if full_run else "sample_reconcile_failed")
            return 1
        if not full_run:
            print(f"\nChế độ --sample: đối chiếu đạt trên {n_silver:,} dòng; chỉ dựng gold_staging, KHÔNG đổi tên sang gold.")
            save("sample_reconcile_passed")
            return 0
        if args.no_swap:
            print("\nĐối chiếu đạt; --no-swap nên chưa đổi tên schema.")
            save("reconcile_passed_not_swapped")
            return 0
        with timer.step("Đổi tên gold_staging -> gold trong một giao dịch"):
            swap_schemas(con, pg)
        report["swapped"] = True
        report["gold_fact_rows_after_swap"] = pg.scalar("select count(*) from gold.fact_trung_thau")
        print(f"\nĐẠT: schema gold đã thay thế bản cũ ({report['gold_fact_rows_after_swap']:,} dòng fact).")
        save("passed_swapped")
        return 0
    except SystemExit as exc:
        print(mask(exc.code if isinstance(exc.code, str) else f"exit {exc.code}"))
        report["error"] = mask(exc.code)
        save("stopped")
        return 1
    except Exception as exc:                  # noqa: BLE001 - mọi lỗi phải dừng và ghi lại, gold cũ giữ nguyên
        print(f"LỖI: {type(exc).__name__}: {mask(exc)}")
        report["error"] = f"{type(exc).__name__}: {mask(exc)}"
        save("error")
        return 1
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())

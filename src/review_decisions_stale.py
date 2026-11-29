"""Báo cáo QUYẾT ĐỊNH LỖI THỜI cho mỗi lần chạy Silver (task 24/11, việc 5). CHỈ ĐỌC: không đổi dữ liệu, không chặn lượt chạy.

Một quyết định (config/review_decisions.csv + manufacturer_aliases.json) là lỗi thời khi giá trị của nó không còn xuất hiện trong Silver vừa chạy, hoặc khi hai key của một quyết định
gộp nay đã khác nhau / một quyết định không gộp nay lại trùng. Báo cáo giúp người duyệt thấy bảng nào cần dọn; không tự xóa gì.

Trạng thái: alias_het_dong (không dòng nào có key trước alias = nguồn), khong_con (không key nào của quyết định còn trong dữ liệu), key_hai_phia_da_khac (quyết định gộp nhưng hai key
đang khác nhau), da_bi_gop (quyết định không gộp nhưng hai key trùng nhau), nhom_khong_con (nhóm hàng của ngoại lệ HS không còn trong luật nhóm), ma_khong_con (mã tỉnh không còn).
Hàm thuần `stale_rows(...)` để test; `write_report(run_id)` đọc Silver bằng DuckDB (memory 1GB, 1 luồng) và ghi reports/silver/stale_decisions/stale_decisions_<run_id>.csv (cạnh báo cáo lượt chạy Silver; Silver truyền REPORT_DIR/SILVER_DIR của chính nó).
"""
import csv
import json
import logging
from collections import Counter
from pathlib import Path

from equipment_normalization import identity
from equipment_normalization import review_decisions as rd

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]
SILVER_DIR = ROOT / "data" / "silver" / "equipments"
REPORT_DIR = ROOT / "reports" / "silver" / "stale_decisions"
COLUMNS = ["nguon", "quyet_dinh", "trang_thai", "so_dong", "ghi_chu"]


def key_counts(manufacturer_counts):
    """{giá trị hãng: số dòng} -> (số dòng theo key TRƯỚC alias, số dòng theo key SAU alias), tính bằng bộ luật đã nạp (identity.load_rules())."""
    rules = identity.IDENTITY_RULES
    aliases = rules["aliases"]
    pre, post = Counter(), Counter()
    rules["aliases"] = {}
    identity.manufacturer_key.cache_clear()
    try:
        for value, rows in manufacturer_counts.items():
            result = identity.manufacturer_key(value)
            if result["manufacturer_status"] == "accepted" and result["manufacturer_key"]:
                pre[result["manufacturer_key"]] += rows
    finally:
        rules["aliases"] = aliases
        identity.manufacturer_key.cache_clear()
    for key, rows in pre.items():
        post[aliases.get(key, key)] += rows
    return pre, post


def stale_rows(decisions, json_aliases, pre, post, groups=None, province_codes=None):
    """-> danh sách (nguon, quyet_dinh, trang_thai, so_dong, ghi_chu) cho quyết định có vấn đề."""
    aliases = rd.merge_aliases(json_aliases, decisions)

    def final(key):
        return aliases.get(key, key)

    out = []
    for source, target in sorted(json_aliases.items()):
        if pre.get(source, 0) == 0:
            out.append(("manufacturer_aliases.json", f"{source} -> {target}", "alias_het_dong", 0, "không dòng nào có key trước alias bằng nguồn"))
    for row in decisions:
        loai, a, b = row["loai"], row["gia_tri_a"], row["gia_tri_b"]
        label = f"{loai}: {a} | {b}" if b else f"{loai}: {a}"
        if loai in rd.ALIAS_TYPES and pre.get(a, 0) == 0:
            out.append(("review_decisions.csv", label, "alias_het_dong", 0, "không dòng nào có key trước alias bằng nguồn"))
        elif loai in ("alias_cap", "alias_cau_noi") and row["quyet_dinh"] in ("gop", "khong_gop") and a != b:
            present_a = pre.get(a, 0) + post.get(a, 0)
            present_b = pre.get(b, 0) + post.get(b, 0)
            if not present_a and not present_b:
                out.append(("review_decisions.csv", label, "khong_con", 0, "cả hai key không còn trong dữ liệu"))
            elif row["quyet_dinh"] == "gop" and present_a and present_b and final(a) != final(b):
                out.append(("review_decisions.csv", label, "key_hai_phia_da_khac", present_a + present_b, "quyết định gộp nhưng hai key đang khác nhau"))
            elif row["quyet_dinh"] == "khong_gop" and present_a and present_b and final(a) == final(b):
                out.append(("review_decisions.csv", label, "da_bi_gop", present_a + present_b, "quyết định không gộp nhưng hai key đang trùng"))
        elif loai == "ten_tran" and post.get(a, 0) == 0 and pre.get(a, 0) == 0:
            out.append(("review_decisions.csv", label, "khong_con", 0, "tên trần không còn là key nào"))
        elif loai.startswith("hs_ngoai_le") and groups is not None and not b and a not in groups:
            out.append(("review_decisions.csv", label, "nhom_khong_con", 0, "nhóm hàng không còn trong config/product_group_rules.json"))
        elif loai == "tinh_ghi_de" and province_codes is not None and a not in province_codes:
            out.append(("review_decisions.csv", label, "ma_khong_con", 0, "mã tỉnh không còn trong locations_raw"))
    return out


def write_report(run_id, silver_dir=SILVER_DIR, report_dir=REPORT_DIR):
    """Đọc Silver của lượt `run_id`, ghi báo cáo, trả tóm tắt. Mọi lỗi ở đây chỉ được ghi log, không làm hỏng lượt Silver."""
    import duckdb
    con = duckdb.connect()
    con.execute("SET memory_limit='1GB'")
    con.execute("SET threads=1")
    glob = f"{Path(silver_dir).as_posix()}/**/*.parquet"
    con.execute(f"create view s as select * from read_parquet('{glob}', union_by_name=true) where transform_run_id = '{run_id}'")
    counts = dict(con.execute("select manufacturer, count(*) from s where manufacturer is not null group by 1").fetchall())
    codes = {r[0] for r in con.execute("""select distinct x.provCode from (select unnest(from_json(locations_raw, '[{"provCode":"VARCHAR"}]')) x from s
                                          where locations_raw is not null and json_valid(locations_raw))""").fetchall()}
    identity.load_rules()
    pre, post = key_counts(counts)
    decisions = rd.load_decisions(identity.DECISIONS_PATH)
    json_aliases = json.loads(identity.ALIAS_RULES_PATH.read_bytes().decode("utf-8-sig"))
    try:
        from equipment_normalization import product_groups
        rules = product_groups.PRODUCT_GROUP_RULES or product_groups.load_rules()
        groups = set(rules["groups"])
    except Exception:  # noqa: BLE001 - chỉ để kiểm nhóm; thiếu thì bỏ qua
        groups = None
    rows = stale_rows(decisions, json_aliases, pre, post, groups, codes)
    report_dir = Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    path = report_dir / f"stale_decisions_{run_id}.csv"
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\r\n")
        writer.writerow(COLUMNS)
        writer.writerows(rows)
    summary = {"file": str(path), "so_quyet_dinh_bang": len(decisions), "so_alias_json": len(json_aliases), "so_dong_lot_thoi": len(rows), "theo_trang_thai": dict(Counter(r[2] for r in rows))}
    logger.info("Quyết định lỗi thời (chỉ đọc, không chặn): %s", summary)
    return summary

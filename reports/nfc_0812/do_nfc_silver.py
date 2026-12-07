"""task_0812_chuan_hoa_nfc.md, đo trước/sau trên TOÀN Silver hiện hành (không cần Gold đầy đủ): giá trị và dòng fact khác dạng NFC ở các cột hiển thị và tìm kiếm.
TRƯỚC = bảng o_hang/o_sp (lượt tính tên trước khi sửa NFC, ngay trước task này) + cột Gold đang chạy (g_hang, g_sp). SAU = n_hang/n_sp (tinh_moi.py chạy với mã mới).
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/nfc_0812/do_nfc_silver.py   Ghi reports/nfc_0812/do_nfc_silver.md"""
import unicodedata
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
con = duckdb.connect(str(ROOT / "data" / "work_display_0612.duckdb"), read_only=True)
con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
SPECS = [  # (nhãn, bảng, cột, bảng fact-count)
    ("Gold đang chạy: dim_hang.ten_hien_thi", "g_hang", "ten_hien_thi", "g_hang"), ("Gold đang chạy: dim_san_pham.ten_hien_thi", "g_sp", "ten_hien_thi", "g_sp"),
    ("trước: dim_hang.ten_hien_thi", "o_hang", "ten_hien_thi", "g_hang"), ("trước: dim_hang.hang_tim_kiem", "o_hang", "hang_tim_kiem", "g_hang"),
    ("trước: dim_san_pham.ten_hien_thi", "o_sp", "ten_moi", "g_sp"), ("trước: dim_san_pham.model_hien_thi", "o_sp", "model_hien_thi", "g_sp"),
    ("trước: dim_san_pham.model_tim_kiem", "o_sp", "model_tim_kiem", "g_sp"), ("trước: dim_san_pham.ten_tim_kiem_gold", "o_sp", "ten_tim_kiem_gold", "g_sp"),
    ("sau: dim_hang.ten_hien_thi", "n_hang", "ten_hien_thi", "g_hang"), ("sau: dim_hang.hang_tim_kiem", "n_hang", "hang_tim_kiem", "g_hang"),
    ("sau: dim_san_pham.ten_hien_thi", "n_sp", "ten_moi", "g_sp"), ("sau: dim_san_pham.model_hien_thi", "n_sp", "model_hien_thi", "g_sp"),
    ("sau: dim_san_pham.model_tim_kiem", "n_sp", "model_tim_kiem", "g_sp"), ("sau: dim_san_pham.ten_tim_kiem_gold", "n_sp", "ten_tim_kiem_gold", "g_sp"),
]
KEY = {"g_hang": "manufacturer_key", "g_sp": "comparison_key", "o_hang": "manufacturer_key", "n_hang": "manufacturer_key", "o_sp": "comparison_key", "n_sp": "comparison_key"}
md = ["# Đo NFC trên toàn Silver run 20261206_022532_261903 (giá trị khác dạng NFC của chính nó)", "", "| cột | giá trị khác NFC | dòng fact | tổng giá trị |", "|---|---:|---:|---:|"]
after_bad = 0
for lab, tab, col, ft in SPECS:
    k = KEY[tab]
    rows = con.execute(f"select t.{col}, f.n_fact from {tab} t join {ft} f on f.{KEY[ft]} = t.{k} where t.{col} is not null").fetchall()
    bad = [(v, n) for v, n in rows if not unicodedata.is_normalized("NFC", v)]
    md.append(f"| {lab} | {len(bad)} | {sum(n for _, n in bad)} | {len(rows)} |")
    if lab.startswith("sau"):
        after_bad += len(bad)
md += ["", f"Tổng giá trị khác NFC ở các cột SAU: {after_bad}"]
(Path(__file__).resolve().parent / "do_nfc_silver.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))

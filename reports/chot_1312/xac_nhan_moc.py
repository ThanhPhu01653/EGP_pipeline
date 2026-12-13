"""Task 13/12, Việc 0: xác nhận mốc số liệu cuối (lượt tự động 13/12). CHỈ ĐỌC. Ghi reports/chot_1312/moc_1312.md; thoát mã khác 0 nếu một điều kiện sai.
Chạy: PGHOST=host.docker.internal PYTHONPATH=src:reports/powerbi_check .venv-docker/bin/python reports/chot_1312/xac_nhan_moc.py"""
import glob
import json
import sys
from pathlib import Path

import pgq

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
rec_path = sorted(glob.glob(str(ROOT / "reports" / "gold_load" / "reconcile_20261213_*.json")))
rec_path = [p for p in rec_path if not p.endswith("_sample.json")][-1]
rec = json.load(open(rec_path, encoding="utf-8"))
q = lambda s: pgq.q(s)[1]
lines, bad = [f"# Mốc số liệu cuối: lượt tự động 13/12", "", f"Nguồn: `{Path(rec_path).relative_to(ROOT)}` và `etl.etl_run_log`, `gold.*` (chỉ đọc), kiểm lúc chạy script này.", ""], []


def ok(name, cond, detail=""):
    lines.append(f"- [{'ĐẠT' if cond else 'SAI'}] {name}" + (f": {detail}" if detail else ""))
    if not cond:
        bad.append(name)


log = q("select run_id, started_at::text, finished_at::text, status, coalesce(failed_step,''), crawl_rows, silver_rows, gold_fact_rows, latest_data_date::text from etl.etl_run_log order by started_at desc limit 3")
lines += ["## etl.etl_run_log (3 lượt gần nhất)", "", "| run_id | bắt đầu | kết thúc | trạng thái | bước lỗi | crawl | silver | fact | dữ liệu mới nhất |", "|---|---|---|---|---|---:|---:|---:|---|"]
lines += ["| " + " | ".join(str(x) for x in r) + " |" for r in log]
last = log[0]
lines += ["", "## Lượt chốt", ""]
checks = rec["checks"]
n_ok = sum(1 for c in checks if c["ok"])
lines += [f"- Silver run: `{rec['silver_run']}`; chế độ {rec['mode']}; trạng thái {rec['status']}; đã swap: {rec['swapped']}",
          f"- Bắt đầu {rec['started_at']}, kết thúc {rec['finished_at']}; RAM đỉnh {rec['peak_rss_mb']} MB; {rec['silver_files_read']}/{rec['silver_files_total']} file Silver ({rec['first_file']} → {rec['last_file']})",
          f"- Dòng Silver {rec['silver_rows']:,}, dòng fact sau swap {rec['gold_fact_rows_after_swap']:,}; ngày dữ liệu mới nhất {last[8]}",
          f"- Điều kiện đối chiếu đạt {n_ok}/{len(checks)}; bất biến Silver đạt {sum(1 for c in rec['silver_invariants'] if c['ok'])}/{len(rec['silver_invariants'])}", "", "### Thời gian từng bước", "", "| bước | giây |", "|---|---:|"]
lines += [f"| {t['step']} | {t['seconds']} |" for t in rec["timings"]]
lines += ["", "## Xác nhận nội dung Gold", ""]
ok("lượt chốt thành công", rec["status"] == "passed_swapped" and rec["swapped"] and last[3] == "success" and last[7] == rec["silver_rows"], f"status={rec['status']}, etl_run_log.status={last[3]}, run {last[0]}")
ok("mọi điều kiện đối chiếu đạt", n_ok == len(checks), f"{n_ok}/{len(checks)}")
fact = q("select count(*) from gold.fact_trung_thau")[0][0]
ok("số dòng fact trong Gold = Silver", fact == rec["silver_rows"], f"{fact:,} / {rec['silver_rows']:,}")
grp = q("select nhom_cap_2, ma_nhom_phu_luc, ten_nhom_day_du from gold.dim_nhom_hang where ma_nhom_phu_luc is not null order by ma_nhom_phu_luc")
ok("Nhóm 1–9 có tên, không còn mã trần", len(grp) == 9 and all(g[0].startswith(f"Nhóm {i + 1}: ") and g[2] for i, g in enumerate(grp)) and q("select count(*) from gold.dim_nhom_hang where nhom_cap_2 ~ '^N0[1-9]$'")[0][0] == 0,
   "; ".join(g[0] for g in grp[:2]) + " …")
ok("loại hàng v7: luật lệch giá bỏ qua bao bì có trong lượt chạy", rec["loai_hang_lech_gia"].get("don_vi_bao_bi_bo_qua") and rec["loai_hang_lech_gia"]["san_pham_bi_loai"] == 123, f"{rec['loai_hang_lech_gia']['san_pham_bi_loai']} sản phẩm bị loại ({rec['loai_hang_lech_gia']['loai_hang_anh_huong']} loại hàng); {rec['loai_hang']['loai_hang_co_san_pham']} loại hàng có sản phẩm")
cols = {r[0] for r in q("select column_name from information_schema.columns where table_schema='gold' and table_name in ('dim_hang','dim_san_pham','dim_nhom_hang')")}
need = {"la_nhieu_hang", "hang_tim_kiem", "model_hien_thi", "model_tim_kiem", "ten_tim_kiem_gold", "ten_nhom_day_du"}
ok("tên hiển thị v2: có đủ cột mới", need <= cols, ", ".join(sorted(need - cols)) or "đủ 6 cột")
ok("tên hiển thị v2: có hãng nhiều hãng và ô model/tên tìm kiếm được điền", q("select count(*) from gold.dim_hang where la_nhieu_hang")[0][0] > 0 and q("select count(*) from gold.dim_san_pham where product_key<>-1 and ten_hien_thi is not null and ten_tim_kiem_gold is null")[0][0] == 0,
   f"{q('select count(*) from gold.dim_hang where la_nhieu_hang')[0][0]} hãng la_nhieu_hang")
nfc = [("dim_don_vi_mua", "ten_don_vi"), ("dim_hang", "ten_hien_thi"), ("dim_hang", "hang_tim_kiem"), ("dim_loai_hang", "ten_loai_hang"), ("dim_san_pham", "ten_hien_thi"), ("dim_san_pham", "model_hien_thi"),
       ("dim_san_pham", "model_tim_kiem"), ("dim_san_pham", "ten_tim_kiem_gold"), ("dim_nhom_hang", "nhom_cap_2"), ("dim_nhom_hang", "ten_nhom_day_du")]
tot = 0
for t, c in nfc:
    n = q(f"select count(*) from gold.{t} where {c} is not null and not ({c} is nfc normalized)")[0][0]
    tot += n
    if n:
        lines.append(f"  - {t}.{c}: {n} giá trị chưa NFC")
ok("mọi cột hiển thị và tìm kiếm ở dạng NFC (PostgreSQL IS NFC NORMALIZED)", tot == 0, f"{len(nfc)} cột, {tot} giá trị chưa NFC")
ok("không có cảnh báo trong lượt chạy", not rec["warnings"], f"{len(rec['warnings'])} cảnh báo")
lines += ["", f"**Kết luận: {'MỐC HỢP LỆ, làm tiếp' if not bad else 'DỪNG: ' + '; '.join(bad)}**"]
(OUT / "moc_1312.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
sys.exit(1 if bad else 0)

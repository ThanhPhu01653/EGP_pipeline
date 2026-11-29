"""Dựng thử bản xuất của gold.v_tra_cuu_loai_hang từ bảng làm việc (data/work_loai_hang.duckdb: assign2 + fact) khi Gold đầy đủ CHƯA nạp.
Cùng quy tắc với sql/gold/03_loai_hang.sql (dòng sạch, giá theo đơn vị gốc, cửa sổ 12/24/36 tháng theo ngày mốc dữ liệu); chỉ để chạy thử check_quotes.py,
KHÔNG thay Gold. Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/tra_danh_muc/stats_from_work.py reports/tra_danh_muc/stats_work.csv"""
import csv
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "loai_hang_v1"))
from common import connect  # noqa: E402

out = sys.argv[1] if len(sys.argv) > 1 else "stats_work.csv"
ASSIGN = sys.argv[2] if len(sys.argv) > 2 else "assign2"          # bảng gán loại hàng trong bảng làm việc (v3: assign3)
assert ASSIGN in ("assign2", "assign3")
con = connect(read_only=True)
rows = con.execute(f"""
with moc as (select max(published_date) d from fact),
m as (select a.ma_loai_hang, a.ten_loai_hang, f.base_unit, f.price_per_base_unit::double gia, f.published_date ngay, f.comparison_key, moc.d moc,
             f.published_date >= moc.d - interval 12 month t12, f.published_date >= moc.d - interval 24 month t24
      from fact f join {ASSIGN} a using (comparison_key), moc
      where a.ma_loai_hang is not null and f.price_flag = 'none' and f.base_unit is not null and f.price_per_base_unit > 0
        and f.published_date >= moc.d - interval 36 month),
w as (select ma_loai_hang, base_unit, case when count(*) filter (where t12) >= 3 then 12 when count(*) filter (where t24) >= 3 then 24 else 36 end cs from m group by 1, 2)
select m.ma_loai_hang, any_value(m.ten_loai_hang) ten_loai_hang, m.base_unit don_vi_goc, w.cs cua_so_thang, count(*) so_dong_sach,
       quantile_cont(m.gia, 0.25) p25, quantile_cont(m.gia, 0.5) trung_vi, quantile_cont(m.gia, 0.75) p75, count(*) >= 3 du_lieu_du, any_value(m.moc) ngay_moc_du_lieu
from m join w on w.ma_loai_hang = m.ma_loai_hang and w.base_unit = m.base_unit and (w.cs = 36 or (w.cs = 24 and m.t24) or (w.cs = 12 and m.t12))
group by m.ma_loai_hang, m.base_unit, w.cs order by 1, 3""").fetchall()
cols = ["ma_loai_hang", "ten_loai_hang", "don_vi_goc", "cua_so_thang", "so_dong_sach", "p25", "trung_vi", "p75", "du_lieu_du", "ngay_moc_du_lieu"]
with open(out, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(cols)
    w.writerows(rows)
print(len(rows), "dòng ->", out)

"""Khảo sát tên sản phẩm của các cặp (loại hàng, đơn vị gốc) cần đề xuất trục (mục 5 v3): in trung vị giá từng sản phẩm, chỉ đọc.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/v3_explore_axes.py HH.RUA ml [top]"""
import sys
from common import *

ma, unit = sys.argv[1], sys.argv[2]
top = int(sys.argv[3]) if len(sys.argv) > 3 else 40
con = connect(read_only=True)
rows = con.execute("""select f.comparison_key, p3.ten_hien_thi, count(*) n, quantile_cont(f.price_per_base_unit::double, 0.5) med
                      from fact f join assign3 a using(comparison_key) join prod3 p3 using(comparison_key)
                      where a.ma_loai_hang = ? and f.base_unit = ? and f.price_flag = 'none' and f.price_per_base_unit > 0 group by 1, 2 order by med""", [ma, unit]).fetchall()
print(len(rows), "sản phẩm,", sum(r[2] for r in rows), "dòng sạch")
for r in rows[:top // 2]:
    print(f"{r[3]:>14,.1f} n={r[2]:<4} {r[1][:110]}")
print("   ...")
for r in rows[-(top // 2):]:
    print(f"{r[3]:>14,.1f} n={r[2]:<4} {r[1][:110]}")

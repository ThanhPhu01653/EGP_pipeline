"""Độ nhạy ngưỡng Gold (chỉ đọc): số dòng mỗi cờ khi đổi n tối thiểu (2/3/5), hệ số ngoại lệ (5/10/20) và dung sai tổng (0,05/0,1/0,2); và tác động đơn vị tương đương. Ghi G_thresholds.csv, G_summary.json."""
import json
from audit_common import *
con = connect()
con.execute("""create temp table m as select comparison_key, count(*) n, median(unit_price::double) med from s where identity_tier='identified' and unit_price>0 group by 1""")
con.execute("create temp table b as select s.comparison_key, s.unit_price::double p, s.quantity::double q, m.n, m.med from s join m using (comparison_key) where s.identity_tier='identified' and s.unit_price>0")
tot = con.execute("select count(*) from s where identity_tier='identified' and unit_price>0").fetchone()[0]
rows = []
for nmin in (2, 3, 5):
    for k in (5, 10, 20):
        for tol in (0.05, 0.1, 0.2):
            r = con.execute(f"""select count(*) filter (where n < {nmin}), count(*) filter (where n >= {nmin} and q >= 3 and abs(p/med/q-1) <= {tol}),
              count(*) filter (where n >= {nmin} and not (q >= 3 and abs(p/med/q-1) <= {tol}) and (p/med >= {k} or p/med <= {1/k})) from b""").fetchone()
            rows.append((nmin, k, tol, r[0], r[1], r[2], r[0] + r[1] + r[2]))
write_csv("G_thresholds.csv", ["n_toi_thieu", "he_so_ngoai_le", "dung_sai_tong", "no_group", "suspected_total", "price_outlier", "tong_dong_bi_loai"], rows)
base = next(r for r in rows if r[:3] == (3, 10, 0.1))
ue = con.execute("select count(*) filter (where unit_compare <> unit_standard), count(*) from s where unit_standard in ('cái','chiếc','cây','sợi','bộ','ống') and unit_status in ('accepted','mapped')").fetchone()
json.dump({"dong_identified_gia_duong": tot, "co_so": dict(zip(["no_group","suspected_total","price_outlier"], base[3:6])), "don_vi_tuong_duong_dong_doi_unit_compare": ue[0], "dong_don_vi_dem": ue[1]},
          open(OUT / "G_summary.json", "w"), ensure_ascii=False, indent=1)
for r in rows:
    if (r[0], r[1], r[2]) in {(3,10,0.1),(2,10,0.1),(5,10,0.1),(3,5,0.1),(3,20,0.1),(3,10,0.05),(3,10,0.2)}: print(r)
print(tot, ue)

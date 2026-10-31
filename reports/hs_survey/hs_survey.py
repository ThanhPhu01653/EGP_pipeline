"""Khảo sát mã HS (hs_code_raw = maHs) trên Silver run 20261031_112520_812384. Chỉ đọc; ghi CSV/JSON vào reports/hs_survey/.
Chạy: cd /project && .venv-docker/bin/python reports/hs_survey/hs_survey.py
Định nghĩa "maHs hợp lệ" (cấu trúc, KHÔNG xác minh mã có tồn tại trong biểu thuế): bỏ khoảng trắng/dấu chấm/gạch ngang/xuống dòng,
chữ thường; khớp ^\\d{4}(\\d{2}(\\d{2}(\\d{2})?)?)?x*$ (4/6/8/10 chữ số, đuôi 'xx..' cho phép như '9018.xxxx') và chương (2 số đầu) 01-97.
hs4 = 4 chữ số đầu; hs2 = chương."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
SILVER_GLOB = (project_root() / "data/silver/equipments/**/*.parquet").as_posix()
import csv, json, random, re
from collections import Counter
from pathlib import Path
import duckdb
OUT = project_root() / "reports/hs_survey"; SEED = 20261031; RUN = None
con = duckdb.connect()
con.execute(f"create view raw as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
_n, RUN = con.execute("select count(distinct transform_run_id), min(transform_run_id) from raw").fetchone(); assert _n == 1
con.execute(r"""create table h as select source_id, equipment_name, comparison_key, identity_tier, year(published_date) y, published_date, hs_code_raw,
  lower(regexp_replace(coalesce(hs_code_raw,''), '[\s.\-]', '', 'g')) n from raw""")
con.execute(r"""alter table h add column dig varchar; update h set dig = regexp_replace(n,'x+$','')""")
con.execute(r"""alter table h add column cat varchar; update h set cat = case
  when hs_code_raw is null or n='' then 'rong'
  when regexp_matches(n,'^\d{4}(\d{2}(\d{2}(\d{2})?)?)?x*$') and substr(n,1,2) between '01' and '97' then 'hop_le'
  when regexp_matches(n,'^\d{4}(\d{2}(\d{2}(\d{2})?)?)?x*$') then 'chuong_ngoai_01_97'
  when regexp_matches(n,'^\d+x*$') and length(dig) < 4 then 'so_ngan_duoi_4_chu_so'
  when regexp_matches(n,'^\d+x*$') then 'so_do_dai_le_hoac_dai_hon_10'
  when regexp_matches(n,'^[^0-9a-zà-ỹ]+$') then 'chi_ky_hieu_placeholder'
  when regexp_matches(n,'^\d{4}') then 'bat_dau_bang_4_so_nhung_lan_van_ban_hoac_nhieu_ma'
  when regexp_matches(n,'\d{4}') then 'chua_day_4_so_trong_van_ban'
  else 'chu_hoac_rac_khong_co_ma' end""")
con.execute("alter table h add column hs4 varchar; update h set hs4 = case when cat='hop_le' then substr(n,1,4) end")
con.execute("alter table h add column hs2 varchar; update h set hs2 = substr(hs4,1,2)")
N = con.execute("select count(*) from h").fetchone()[0]
def w(name, hdr, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8-sig") as f:
        cw = csv.writer(f); cw.writerow(hdr); cw.writerows(rows)
pct = lambda a, b: round(100 * a / b, 2) if b else None
summary = {"run": RUN, "rows": N}
# ---- 1. hợp lệ ----
valid = con.execute("select count(*) from h where cat='hop_le'").fetchone()[0]
summary["valid_rows"] = valid; summary["valid_pct"] = pct(valid, N)
w("1a_phan_loai_gia_tri.csv", ["loai", "so_dong", "pct"], [(c, n, pct(n, N)) for c, n in con.execute("select cat,count(*) from h group by 1 order by 2 desc").fetchall()])
w("1b_theo_nam.csv", ["nam", "so_dong", "hop_le", "pct_hop_le"], [(y, n, v, pct(v, n)) for y, n, v in con.execute("select y,count(*),count(*) filter (where cat='hop_le') from h group by 1 order by 1").fetchall()])
w("1c_theo_giai_doan_2023-08_2024-01.csv", ["giai_doan", "so_dong", "hop_le", "pct_hop_le"], [(g, n, v, pct(v, n)) for g, n, v in con.execute("""select case when published_date between date '2023-08-01' and date '2024-01-31' then '2023-08..2024-01' else 'ngoai_giai_doan' end,
  count(*),count(*) filter (where cat='hop_le') from h group by 1 order by 1""").fetchall()])
w("1d_theo_identity_tier.csv", ["identity_tier", "so_dong", "hop_le", "pct_hop_le"], [(t, n, v, pct(v, n)) for t, n, v in con.execute("select identity_tier,count(*),count(*) filter (where cat='hop_le') from h group by 1 order by 2 desc").fetchall()])
w("1e_phan_bo_do_dai_ma_chuan_hoa.csv", ["do_dai_chu_so_sau_chuan_hoa", "so_dong"], con.execute("select length(dig),count(*) from h where cat not in ('rong') and regexp_matches(n,'^\\d+x*$') group by 1 order by 1").fetchall())
w("1f_do_dai_chuoi_goc.csv", ["do_dai_chuoi_goc", "so_dong"], con.execute("select length(hs_code_raw),count(*) from h group by 1 order by 2 desc").fetchall())
w("1g_top_gia_tri_rac.csv", ["loai", "gia_tri_goc_repr", "so_dong"], [(c, repr(v), n) for c, v, n in con.execute("""select cat,hs_code_raw,count(*) n from h where cat not in ('hop_le','rong') group by 1,2 order by 3 desc limit 80""").fetchall()])
w("1h_rong_theo_nam.csv", ["nam", "null", "chuoi_rong_hoac_khoang_trang"], con.execute("select y,count(*) filter (where hs_code_raw is null),count(*) filter (where hs_code_raw is not null and n='') from h group by 1 order by 1").fetchall())
# ---- 2. chương / nhóm ----
w("2a_theo_chuong_hs2.csv", ["chuong_hs2", "so_dong", "pct_tren_dong_hop_le", "so_hs4_khac_nhau"], [(c, n, pct(n, valid), d) for c, n, d in con.execute("select hs2,count(*),count(distinct hs4) from h where cat='hop_le' group by 1 order by 2 desc").fetchall()])
hs4 = con.execute("select hs4,count(*),count(distinct equipment_name),count(distinct comparison_key) from h where cat='hop_le' group by 1 order by 2 desc").fetchall()
summary["distinct_hs4"] = len(hs4)
rng = random.Random(SEED); top = []
for code, n, dn, dk in hs4[:30]:
    names = [r[0] for r in con.execute("select distinct equipment_name from h where hs4=? and equipment_name is not null order by 1", [code]).fetchall()]
    s = rng.sample(names, min(5, len(names))); top.append([code, n, pct(n, valid), dn, dk] + s + [""] * (5 - len(s)))
w("2b_top30_hs4.csv", ["hs4", "so_dong", "pct_tren_dong_hop_le", "so_ten_thiet_bi_khac_nhau", "so_comparison_key", "ten_mau_1", "ten_mau_2", "ten_mau_3", "ten_mau_4", "ten_mau_5"], top)
w("2c_tat_ca_hs4.csv", ["hs4", "so_dong", "so_ten_thiet_bi_khac_nhau", "so_comparison_key"], hs4)
summary["top30_hs4_cover_pct_of_valid"] = pct(sum(r[1] for r in hs4[:30]), valid)
# ---- 3. nhất quán theo comparison_key ----
con.execute("""create table kc as select comparison_key ck, count(*) n_all, count(*) filter (where hs4 is not null) n_hs, count(distinct hs4) n_distinct,
  list_sort(list(distinct hs4) filter (where hs4 is not null)) codes from h where comparison_key is not null group by 1""")
base = con.execute("select count(*), count(*) filter (where n_distinct<=1) from kc where n_all>=3").fetchone()
strict = con.execute("select count(*), count(*) filter (where n_distinct<=1), count(*) filter (where n_distinct=0) from kc where n_hs>=3").fetchone()
mixed = con.execute("select count(*) from kc where n_all>=3 and n_hs>0 and n_hs<n_all").fetchone()[0]
summary["consistency"] = {
 "keys_ge3_rows_total": base[0], "keys_ge3_rows_with_hs_le1_distinct_hs4": base[1], "pct": pct(base[1], base[0]),
 "keys_ge3_rows_with_valid_hs (chuan chinh)": strict[0], "all_same_hs4": strict[1], "pct_same": pct(strict[1], strict[0]),
 "keys_ge3_rows_total_but_some_rows_lack_hs": mixed}
w("3a_tom_tat_nhat_quan.csv", ["chi_so", "gia_tri"], [(k, json.dumps(v, ensure_ascii=False)) for k, v in summary["consistency"].items()])
w("3b_phan_bo_so_hs4_khac_nhau_moi_key.csv", ["so_hs4_khac_nhau", "so_key"], con.execute("select n_distinct,count(*) from kc where n_hs>=3 group by 1 order by 1").fetchall())
inc = con.execute("select ck,n_all,n_hs,n_distinct,codes from kc where n_hs>=3 and n_distinct>1 order by n_distinct desc, n_hs desc limit 20").fetchall()
rows = []
for ck, na, nh, nd, codes in inc:
    cnt = con.execute("select hs4,count(*) from h where comparison_key=? and hs4 is not null group by 1 order by 2 desc", [ck]).fetchall()
    rows.append((ck, na, nh, nd, "; ".join(f"{c}:{n}" for c, n in cnt)))
w("3c_top20_key_bat_nhat.csv", ["comparison_key", "so_dong", "so_dong_co_hs_hop_le", "so_hs4_khac_nhau", "hs4:so_dong"], rows)
w("3d_top20_key_bat_nhat_theo_so_dong.csv", ["comparison_key", "so_dong", "so_dong_co_hs_hop_le", "so_hs4_khac_nhau", "hs4:so_dong"],
  [(ck, na, nh, nd, "; ".join(f"{c}:{n}" for c, n in con.execute("select hs4,count(*) from h where comparison_key=? and hs4 is not null group by 1 order by 2 desc", [ck]).fetchall()))
   for ck, na, nh, nd, _ in con.execute("select ck,n_all,n_hs,n_distinct,codes from kc where n_hs>=3 and n_distinct>1 order by n_hs desc limit 20").fetchall()])
# ---- 4. dòng thiếu maHs: cụm đầu của tên ----
miss = con.execute("select equipment_name from h where cat<>'hop_le'").fetchall()
mn = len(miss); summary["missing_rows"] = mn; summary["missing_pct"] = pct(mn, N)
summary["missing_without_name"] = sum(1 for (x,) in miss if not x)
tok = lambda s: re.findall(r"[^\W_]+(?:[-/][^\W_]+)*", (s or "").lower())
for k in (1, 2, 3):
    c = Counter(" ".join(tok(x)[:k]) for (x,) in miss if x and len(tok(x)) >= 1)
    w(f"4_top30_{k}_tu_dau.csv", [f"cum_{k}_tu_dau", "so_dong_thieu_maHs", "pct_tren_dong_thieu"], [(a, n, pct(n, mn)) for a, n in c.most_common(30)])
    summary[f"top30_{k}gram_cover_pct_of_missing"] = pct(sum(n for _, n in c.most_common(30)), mn)
w("4_thieu_maHs_theo_nam.csv", ["nam", "so_dong", "thieu_maHs", "pct_thieu"], [(y, n, m, pct(m, n)) for y, n, m in con.execute("select y,count(*),count(*) filter (where cat<>'hop_le') from h group by 1 order by 1").fetchall()])
w("4_thieu_maHs_theo_identity_tier.csv", ["identity_tier", "so_dong_thieu_maHs"], con.execute("select identity_tier,count(*) from h where cat<>'hop_le' group by 1 order by 2 desc").fetchall())
json.dump(summary, open(OUT / "summary.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False, indent=1))

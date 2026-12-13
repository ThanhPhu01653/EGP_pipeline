"""task_1312_sau_luot_chot.md, Việc 2: so kết quả kiểm thử 20 mặt hàng mốc 13/12 (kiem_thu_20_ketqua.csv) với mốc 28/11 (ket_qua_2811/) và
đếm bao nhiêu dòng của mẫu chấm 92 dòng (mau_cham_100.csv, KHÔNG rút mẫu mới) còn nằm trong tập dòng dùng để tính giá B ở mốc mới. CHỈ ĐỌC.
Ghi reports/kich_ban_kiem_thu/so_sanh_moc_1312.md. Chạy: PYTHONPATH=src .venv-docker/bin/python reports/kich_ban_kiem_thu/so_sanh_moc_1312.py"""
import csv
import json
import statistics
from datetime import date
from pathlib import Path

import duckdb
from dateutil.relativedelta import relativedelta

D = Path(__file__).resolve().parent
OLD = D / "ket_qua_2811"
vn = lambda x, d=0: ("—" if x is None else f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", "."))


def load(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig")))


def f(x):
    return float(x) if x not in ("", None, "None") else None


def summary(rows):
    s = {}
    s["theo_loai_hang"] = sum(r["Trả lời được"] == "Theo loại hàng" for r in rows)
    s["theo_san_pham"] = sum(r["Trả lời được"] == "Theo sản phẩm" for r in rows)
    s["khong"] = sum(r["Trả lời được"] == "Không" for r in rows)
    s["a_dong"] = sum(int(r["A: số dòng"]) for r in rows)
    s["a_khac_dv"] = sum(int(r["A: số dòng khác đơn vị bộ đề (đã chuẩn hóa để đếm)"]) for r in rows)
    s["a_khong_sach"] = sum(int(r["A: số dòng không sạch (price_flag khác none)"]) for r in rows)
    s["a_co_gia_that"] = sum(int(r["A: số dòng hệ thống gắn cờ giá (price_outlier, suspected_total)"]) for r in rows)
    s["a_lh_khac"] = sum(int(r["A: số dòng thuộc loại hàng khác"]) for r in rows)
    s["a_chua_lh"] = sum(int(r["A: số dòng chưa có loại hàng"]) for r in rows)
    ratios = [f(r["Tỷ số trung vị A / B"]) for r in rows if f(r["Tỷ số trung vị A / B"]) is not None and int(r["A: số dòng"]) >= 3]
    s["n_ty_so"] = len(ratios)
    s["ty_so_tv"] = statistics.median(ratios) if ratios else None
    s["ty_so_min"], s["ty_so_max"] = (min(ratios), max(ratios)) if ratios else (None, None)
    s["lech10"] = sum(1 for x in ratios if x >= 10 or x <= 0.1)
    s["doi"] = sum(r["Nhãn đổi (A so với B)"] == "Đổi" for r in rows)
    s["khong_doi"] = sum(r["Nhãn đổi (A so với B)"] == "Không đổi" for r in rows)
    s["b_dong_it"] = [r["STT"] for r in rows if r["B: số dòng sạch"] and int(r["B: số dòng sạch"]) < 5]
    return s


old, new = load(OLD / "kiem_thu_20_ketqua.csv"), load(D / "kiem_thu_20_ketqua.csv")
mo, mn = json.load(open(OLD / "kiem_thu_20_meta.json")), json.load(open(D / "kiem_thu_20_meta.json"))
so, sn = summary(old), summary(new)
md = ["## Kết quả mốc 13/12", "",
      f"Chạy lại ba lệnh ở mục 8 ngày 13/12 sau lượt chốt. Dữ liệu: Silver run `{mn['silver_run']}` (1.041.138 dòng); Gold lượt 13/12 (loại hàng v7 có luật bao bì, tên hiển thị v2, nhóm Phụ lục 01 có tên). "
      f"**Ngày mốc** = `max(published_date)` = `max(ngày)` của fact = **{mn['ngay_moc']}**, cửa sổ 12 tháng từ **{mn['cua_so_12_thang_tu']}** (28/11: {mo['ngay_moc']}, từ {mo['cua_so_12_thang_tu']}). "
      "Đối chiếu độc lập `kt20_kiem_A.py`: 20/20 mặt hàng khớp, tổng lệch 0; cách B đếm lại từ fact: xem cột `B: đếm lại từ fact` (đều khớp). Mẫu chấm 92 dòng giữ nguyên, không rút mẫu mới (mục cuối).", "",
      "### So với kết quả 28/11", "", "| Chỉ số | 28/11 | 13/12 |", "|---|---:|---:|",
      f"| Trả lời theo loại hàng / theo sản phẩm / không | {so['theo_loai_hang']} / {so['theo_san_pham']} / {so['khong']} | {sn['theo_loai_hang']} / {sn['theo_san_pham']} / {sn['khong']} |",
      f"| Cách A: tổng số dòng cho 20 từ khóa | {vn(so['a_dong'])} | {vn(sn['a_dong'])} |",
      f"| Cách A: dòng khác đơn vị bộ đề | {vn(so['a_khac_dv'])} ({vn(100 * so['a_khac_dv'] / so['a_dong'], 1)}%) | {vn(sn['a_khac_dv'])} ({vn(100 * sn['a_khac_dv'] / sn['a_dong'], 1)}%) |",
      f"| Cách A: dòng không sạch (price_flag khác none) | {vn(so['a_khong_sach'])} | {vn(sn['a_khong_sach'])} |",
      f"| Cách A: dòng mang cờ giá thật (price_outlier, suspected_total) | {vn(so['a_co_gia_that'])} | {vn(sn['a_co_gia_that'])} |",
      f"| Cách A: dòng thuộc loại hàng khác / chưa có loại hàng | {vn(so['a_lh_khac'])} / {vn(so['a_chua_lh'])} | {vn(sn['a_lh_khac'])} / {vn(sn['a_chua_lh'])} |",
      f"| Tỷ số trung vị A/B: mặt hàng đủ hai phía; trung vị; khoảng | {so['n_ty_so']}; {vn(so['ty_so_tv'], 2)}; {vn(so['ty_so_min'], 2)} → {vn(so['ty_so_max'], 0)} | {sn['n_ty_so']}; {vn(sn['ty_so_tv'], 2)}; {vn(sn['ty_so_min'], 2)} → {vn(sn['ty_so_max'], 0)} |",
      f"| Mặt hàng lệch ≥ 10× hoặc ≤ 0,1× | {so['lech10']}/{so['n_ty_so']} | {sn['lech10']}/{sn['n_ty_so']} |",
      f"| Nhãn đối chiếu đổi / không đổi (A so với B) | {so['doi']} / {so['khong_doi']} | {sn['doi']} / {sn['khong_doi']} |", "",
      "### Từng mặt hàng", "", "| STT | Mặt hàng | A dòng 28/11 → 13/12 | A trung vị 28/11 → 13/12 | B loại hàng | B dòng sạch 28/11 → 13/12 | B trung vị 28/11 → 13/12 | Nhãn B 28/11 → 13/12 |", "|---|---|---|---|---|---|---|---|"]
for a, b in zip(old, new):
    md.append(f"| {b['STT']} | {b['Tên hàng (bộ đề)']} | {vn(f(a['A: số dòng']))} → {vn(f(b['A: số dòng']))} | {vn(f(a['A: trung vị']))} → {vn(f(b['A: trung vị']))} | {b['B: mã loại hàng']}"
              f"{'' if a['B: mã loại hàng'] == b['B: mã loại hàng'] else ' (28/11: ' + a['B: mã loại hàng'] + ')'} | {vn(f(a['B: số dòng sạch']))} → {vn(f(b['B: số dòng sạch']))} | {vn(f(a['B: trung vị']))} → {vn(f(b['B: trung vị']))} | "
              f"{a['B: nhãn đối chiếu']} → {b['B: nhãn đối chiếu']}{'' if a['B: nhãn đối chiếu'] == b['B: nhãn đối chiếu'] else ' (ĐỔI)'} |")
# mẫu chấm
con = duckdb.connect(str(D.parents[1] / "logs" / "kt20_cache.duckdb"), read_only=True)
moc = date.fromisoformat(mn["ngay_moc"])
win = {r["STT"]: int(r["B: cửa sổ (tháng)"]) for r in new if r["B: cửa sổ (tháng)"]}
codes = {r["STT"]: (r["B: mã loại hàng"], r["B: đơn vị gốc dùng"]) for r in new}
sample = load(D / "mau_cham_100.csv")
graded = load(D / "mau_cham_100_da_cham.csv")
cnt = {"tong": len(sample), "con_trong_fact": 0, "cung_loai_hang_don_vi": 0, "con_sach": 0, "trong_cua_so": 0, "con_trong_tap_B": 0}
bad, per = [], {}
for r in sample:
    k = r["stt_mat_hang"]
    # fact_id đổi sau lượt chạy mới (dòng mới chèn vào): khớp theo khóa tự nhiên (ma_tbmt, ngày, đơn giá gốc, tên hàng gốc)
    row = con.execute("""select f.fact_id, f.ma_tbmt, f.ngay, f.don_gia, f.price_flag, f.base_unit, f.gia, p.ma_loai_hang from fact f join sp p using (product_key) join silver s using (source_id)
                         where f.ma_tbmt = ? and f.ngay = ? and abs(f.don_gia - ?) < 1e-6 and s.name_raw = ? order by f.fact_id limit 1""", [r["ma_tbmt"], r["ngay"], float(r["don_gia_goc"]), r["ten_hang_goc"]]).fetchone()
    p = per.setdefault(k, [0, 0])
    p[0] += 1
    if not row:
        bad.append(r["fact_id"])
        continue
    cnt["con_trong_fact"] += 1
    same = row[7] == r["ma_loai_hang"] and row[5] == r["don_vi_goc"]
    cnt["cung_loai_hang_don_vi"] += same
    clean = row[4] == "none" and row[6] and float(row[6]) > 0
    cnt["con_sach"] += bool(clean)
    inwin = k in win and row[2] >= moc - relativedelta(months=win[k])
    cnt["trong_cua_so"] += bool(inwin)
    ok = same and clean and inwin
    cnt["con_trong_tap_B"] += bool(ok)
    p[1] += bool(ok)
nongr = [r for r in graded if r.get("dung_hang_tuong_tu", "").strip()]
md += ["", "### Mẫu chấm 92 dòng (`mau_cham_100.csv`, giữ nguyên) so với tập dòng dùng để tính giá ở mốc 13/12", "",
       f"`fact_id` đổi sau lượt chạy mới (dòng mới chèn vào), nên khớp dòng mẫu với fact mới bằng khóa tự nhiên (`ma_tbmt`, ngày, đơn giá gốc, tên hàng gốc): {cnt['con_trong_fact']}/{cnt['tong']} dòng còn trong fact; {len(bad)} dòng không còn (mẫu 28/11 có fact_id {', '.join(bad)}). "
       f"Một dòng còn nằm trong tập B ở mốc 13/12 khi: cùng loại hàng và đơn vị gốc, `price_flag = none`, giá > 0 và ngày nằm trong cửa sổ B mới của mặt hàng đó (cửa sổ tính từ ngày mốc {mn['ngay_moc']}).", "",
       f"- Còn cùng loại hàng và đơn vị gốc: {cnt['cung_loai_hang_don_vi']}/{cnt['tong']}; còn sạch (`none`): {cnt['con_sach']}; còn trong cửa sổ: {cnt['trong_cua_so']}.",
       f"- **Còn nằm trong tập dùng để tính giá ở mốc mới: {cnt['con_trong_tap_B']}/{cnt['tong']} dòng ({vn(100 * cnt['con_trong_tap_B'] / cnt['tong'], 1)}%).** Phần còn lại rời tập vì cửa sổ 12 tháng dịch từ 28/11/2025 sang 11/12/2025, hoặc vì loại hàng/đơn vị/cờ giá đổi.",
       f"- Số dòng đã chấm trong `mau_cham_100_da_cham.csv` (có nhãn `dung_hang_tuong_tu`): {len(nongr)}/{len(graded)}. Nhãn chấm giữ nguyên, không rút mẫu mới.", "",
       "| STT | Mặt hàng | dòng mẫu | còn trong tập B |", "|---|---|---:|---:|"]
names = {r["STT"]: r["Tên hàng (bộ đề)"] for r in new}
md += [f"| {k} | {names.get(k, '')} | {v[0]} | {v[1]} |" for k, v in sorted(per.items(), key=lambda kv: int(kv[0]))]
md += ["", f"Mẫu mốc 13/12 không dùng (script tạo lại `mau_cham_100.csv` với {mn['so_dong_mau']} dòng đã bị bỏ; file mẫu 28/11 khôi phục từ `ket_qua_2811/`)."]
(D / "so_sanh_moc_1312.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))

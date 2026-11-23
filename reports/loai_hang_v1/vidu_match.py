"""Đối chiếu 50 dòng vidu.xlsx với luật loại hàng (bản nháp để thử nghiệm mục 8 tài liệu nhu cầu).
Mỗi dòng: loại hàng khớp (tên + đơn vị gốc), trung vị giá trúng thầu 12 tháng gần nhất theo đơn vị gốc, % chênh của giá báo, nhãn 4 mức.
Giá báo = thành tiền / khối lượng (VND, xem read_vidu.py về quy đổi nghìn đồng). Cửa sổ 12 tháng: published_date >= 2025-11-22 (ngày báo giá 22/11/2026 trừ 12 tháng).
Nhãn: (1) dưới 3 kết quả = chưa đủ dữ liệu; (2) >= 10 lần hoặc <= 0,1 lần trung vị = nghi sai số/đơn vị; (3) trong P25-P75; (4) ngoài P25-P75. Dòng sạch = price_flag none."""
import csv, collections
from common import *
from engine import *
rules = load_rules(ROOT / "reports" / "loai_hang_v1" / "loai_hang_rules_draft.csv"); by = {r.code: r for r in rules}
con = connect(True)
WINDOW = "2025-11-22"
with open(OUT / "vidu_rows.csv", encoding="utf-8-sig", newline="") as f: vid = list(csv.DictReader(f))
def stat12(ma):
    r = con.execute("""select count(*), median(f.price_per_base_unit), quantile_cont(f.price_per_base_unit,0.25), quantile_cont(f.price_per_base_unit,0.75),
        (select count(distinct a2.comparison_key) from assign a2 join fact f2 using(comparison_key) where a2.ma=? and f2.price_flag='none' and f2.published_date >= ?)
        from assign a join fact f using(comparison_key) where a.ma=? and f.price_flag='none' and f.price_per_base_unit>0 and f.published_date >= ?""", [ma, WINDOW, ma, WINDOW]).fetchone()
    allr = con.execute("select count(*), median(f.price_per_base_unit) from assign a join fact f using(comparison_key) where a.ma=? and f.price_flag='none' and f.price_per_base_unit>0", [ma]).fetchone()
    return r, allr
out = []; cache = {}
for v in vid:
    unit = v["don_vi"].strip().lower(); name = norm(v["ten"]); detail = norm(v["chi_tiet"])[:200]
    win, ok, wrong = classify(name, unit, rules)
    via = "ten"
    if not win and not wrong:
        w2, ok2, wrong2 = classify(name + " " + detail, unit, rules)
        if w2 or wrong2: win, ok, wrong, via = w2, ok2, wrong2, "ten+mo_ta"
    row = dict(stt=v["stt"], ten=v["ten"][:90], don_vi=v["don_vi"], khoi_luong=v["khoi_luong"], gia_bao_vnd=v["don_gia_quy_doi_vnd"], ma_loai_hang="", ten_loai_hang="", khop_qua="",
               so_ket_qua_12t="", trung_vi_12t="", p25_12t="", p75_12t="", phan_tram_chenh="", nhan="", trung_vi_toan_ky="", ghi_chu="")
    if win:
        row["ma_loai_hang"], row["ten_loai_hang"], row["khop_qua"] = win.code, win.name, via
        if win.code not in cache: cache[win.code] = stat12(win.code)
        (n, med, p25, p75, nprod), (n_all, med_all) = cache[win.code]
        med, p25, p75, med_all = (None if x is None else float(x) for x in (med, p25, p75, med_all))
        row["so_ket_qua_12t"] = n; row["trung_vi_toan_ky"] = round(med_all, 2) if med_all else ""
        gia = float(v["don_gia_quy_doi_vnd"]) if v["don_gia_quy_doi_vnd"] else None
        if n:
            row["trung_vi_12t"], row["p25_12t"], row["p75_12t"] = round(med, 2), round(p25, 2), round(p75, 2)
        if n < 3 or gia is None: row["nhan"] = "Chưa đủ dữ liệu (dưới 3 kết quả)"
        else:
            ratio = gia / med; row["phan_tram_chenh"] = round((ratio - 1) * 100, 1)
            row["nhan"] = ("Nghi sai số/đơn vị (≥ 10 lần hoặc ≤ 0,1 lần trung vị)" if ratio >= 10 or ratio <= 0.1 else
                           "Trong khoảng P25–P75" if p25 <= gia <= p75 else "Ngoài khoảng P25–P75 (" + ("cao" if gia > p75 else "thấp") + ")")
        if len(ok) > 1: row["ghi_chu"] = "khớp thêm: " + ",".join(r.code for r in ok[1:])
    elif wrong:
        row["ma_loai_hang"], row["ten_loai_hang"], row["khop_qua"] = wrong[0].code, wrong[0].name, via
        row["nhan"] = "Khác đơn vị gốc: chỉ liệt kê"; row["ghi_chu"] = f"luật theo '{wrong[0].row['don_vi_goc']}', dòng báo giá theo '{v['don_vi']}'"
    else:
        row["nhan"] = "Chưa có loại hàng: tìm tự do theo từ khóa"
    out.append(row)
with open(OUT / "vidu_compare.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
cnt = collections.Counter(r["nhan"].split(" (")[0] for r in out)
L = ["# Đối chiếu 50 dòng vidu.xlsx với luật loại hàng v1 (bản nháp)\n", f"Cửa sổ giá: published_date ≥ {WINDOW} (12 tháng trước ngày báo giá 22/11/2026), dòng sạch, giá theo đơn vị gốc. Chi tiết: `vidu_compare.csv`.\n",
     f"- Có loại hàng khớp (tên và đơn vị): {sum(1 for r in out if r['ma_loai_hang'] and not r['nhan'].startswith('Khác'))}/50; khớp tên nhưng khác đơn vị: {sum(1 for r in out if r['nhan'].startswith('Khác'))}; chưa có loại hàng: {sum(1 for r in out if r['nhan'].startswith('Chưa có'))}.\n",
     "- Nhãn: " + "; ".join(f"{k}: {v}" for k, v in cnt.most_common()) + "\n", "\n| STT | Tên | ĐV | Giá báo | Loại hàng | n 12T | Trung vị 12T | % chênh | Nhãn |\n|---|---|---|---:|---|---:|---:|---:|---|"]
for r in out:
    L.append(f"| {r['stt']} | {r['ten'][:44]} | {r['don_vi']} | {r['gia_bao_vnd']} | {r['ma_loai_hang']} | {r['so_ket_qua_12t']} | {r['trung_vi_12t']} | {r['phan_tram_chenh']} | {r['nhan']} |")
(OUT / "vidu_compare.md").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))

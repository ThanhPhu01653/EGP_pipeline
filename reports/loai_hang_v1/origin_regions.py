"""config/origin_regions.csv = reports/silver_rerun_prep/origin_regions_proposal.csv + Đài Loan, Hồng Kông -> Khác (chủ dự án chốt 23/11).
Đo độ phủ trên Silver mới; liệt kê giá trị origin_standard của Silver mới KHÔNG có trong đề xuất (xếp tạm vào Khác để duyệt).
Vùng: Việt Nam / Trung Quốc / G7 (Mỹ, Nhật, Đức, Pháp, Ý, Anh, Canada) / EU ngoài G7 / Khác. Dòng không có nước = 'Chưa xác định' (không phải vùng).
Ghi chú hiển thị cố định (đặt ở Gold): "Nhóm nước sản xuất chỉ để tham khảo; KHÔNG phải phân nhóm theo Thông tư 57/2025 (TT 57 xét theo nơi cấp phép lưu hành và chứng nhận tiêu chuẩn)." """
import csv, collections
from common import *
prop = {}
with open(ROOT / "reports" / "silver_rerun_prep" / "origin_regions_proposal.csv", encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f): prop[r["origin_standard"]] = r
con = connect(True)
rows = con.execute("select origin_standard, count(*) c, count(*) filter (where identity_tier='identified') ci from fact group by 1 order by 2 desc").fetchall()
tot = sum(r[1] for r in rows); tot_id = sum(r[2] for r in rows)
out = []; reg = collections.Counter(); reg_id = collections.Counter(); new = []; members = collections.defaultdict(list)
for n, c, ci in rows:
    if n is None: reg["Chưa xác định"] += c; reg_id["Chưa xác định"] += ci; continue
    if n in prop: v, note = prop[n]["vung_xuat_xu"], prop[n]["ghi_chu"]
    else: v, note = "Khác", "CHƯA CÓ trong đề xuất cũ: xếp tạm Khác, cần duyệt"; new.append((n, c))
    if n in ("đài loan", "hồng kông"): v = "Khác"; note = ("Đài Loan" if n == "đài loan" else "Hồng Kông") + ": Khác (chủ dự án chốt 23/11)"
    reg[v] += c; reg_id[v] += ci; members[v].append((n, c)); out.append(dict(origin_standard=n, vung_xuat_xu=v, so_dong_silver=c, ghi_chu=note))
with open(ROOT / "config" / "origin_regions.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["origin_standard", "vung_xuat_xu", "so_dong_silver", "ghi_chu"]); w.writeheader(); w.writerows(out)
L = []; P = lambda s="": (L.append(s), print(s))
P(f"# Vùng xuất xứ: config/origin_regions.csv ({len(out)} giá trị origin_standard)\n")
P("| Vùng | Dòng Silver | % | Dòng identified | % identified |\n|---|---:|---:|---:|---:|")
for k in ("Việt Nam", "Trung Quốc", "G7", "EU ngoài G7", "Khác", "Chưa xác định"):
    P(f"| {k} | {reg[k]:,} | {100*reg[k]/tot:.2f}% | {reg_id[k]:,} | {100*reg_id[k]/tot_id:.2f}% |")
P(f"\nĐộ phủ (dòng xếp được vào một vùng): {100*(tot-reg['Chưa xác định'])/tot:.2f}% dòng Silver; {100*(tot_id-reg_id['Chưa xác định'])/tot_id:.2f}% dòng identified.")
P(f"Giá trị Silver mới chưa có trong đề xuất cũ: {len(new)} ({sum(c for _, c in new):,} dòng): " + ("; ".join(f"{n} ({c:,})" for n, c in new) or "không"))
odd = [(n, c) for n, c in members["Khác"] if len(n.split()) > 3 or any(ch.isdigit() for ch in n) or "," in n]
P(f"Giá trị trong 'Khác' trông không phải một nước (cần kiểm): {len(odd)}: " + ("; ".join(f"`{n}` ({c:,})" for n, c in odd[:20]) or "không"))
P("Nước lớn trong 'Khác': " + "; ".join(f"{n} ({c:,})" for n, c in members["Khác"][:15]))
(OUT / "origin_regions_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")

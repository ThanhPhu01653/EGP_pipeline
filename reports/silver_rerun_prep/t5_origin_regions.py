"""Mục 5: ánh xạ origin_standard (tên nước đã chuẩn hóa) -> 5 vùng chủ dự án chốt 23/11: Việt Nam / Trung Quốc / G7 / EU ngoài G7 / Khác. Chỉ đọc.
Ghi file ĐỀ XUẤT config: reports/silver_rerun_prep/origin_regions_proposal.csv (chưa đặt vào config/). Vùng nằm ở Gold (dim_xuat_xu), KHÔNG cần chạy lại Silver.
Quy ước đề xuất: G7 = Mỹ, Nhật Bản, Đức, Pháp, Ý, Vương quốc Anh, Canada (Đức/Pháp/Ý thuộc G7 nên KHÔNG tính EU ngoài G7); EU ngoài G7 = 24 nước EU còn lại;
Thụy Sĩ, Na Uy, Thổ Nhĩ Kỳ, Úc, Hàn Quốc, Ấn Độ, Đài Loan, Hồng Kông... = Khác. Dòng không có nước = 'Chưa xác định' (không phải vùng).
Chạy: PYTHONPATH=src:reports/silver_rerun_prep .venv-docker/bin/python reports/silver_rerun_prep/t5_origin_regions.py"""
import csv, collections
from common import *
VN = {"việt nam"}; TQ = {"trung quốc"}
G7 = {"mỹ", "nhật bản", "đức", "pháp", "ý", "vương quốc anh", "canada"}
EU = {"áo", "bỉ", "bulgaria", "croatia", "síp", "séc", "đan mạch", "estonia", "phần lan", "hy lạp", "hungary", "ai-len", "latvia", "lithuania", "litva", "luxembourg", "malta", "hà lan", "ba lan", "bồ đào nha", "romania", "slovakia", "slovenia", "tây ban nha", "thụy điển"}
NOTE = {"đài loan": "Đài Loan: để Khác (chủ dự án quyết nếu muốn gộp Trung Quốc)", "hồng kông": "Hồng Kông: để Khác (như Đài Loan)", "ma cao": "Ma Cao: để Khác", "thổ nhĩ kỳ": "không thuộc EU", "thụy sĩ": "không thuộc EU", "na uy": "không thuộc EU", "vương quốc anh": "G7; đã rời EU"}
def region(n):
    if n is None: return "Chưa xác định"
    if n in VN: return "Việt Nam"
    if n in TQ: return "Trung Quốc"
    if n in G7: return "G7"
    if n in EU: return "EU ngoài G7"
    return "Khác"
con = connect()
rows = con.execute("select origin_standard, count(*) c, count(*) filter (where identity_tier='identified') ci from silver group by 1 order by 2 desc").fetchall()
tot = sum(r[1] for r in rows); tot_id = sum(r[2] for r in rows)
reg = collections.Counter(); reg_id = collections.Counter(); members = collections.defaultdict(list)
for n, c, ci in rows:
    r = region(n if n and n != "không xác định" else None)
    reg[r] += c; reg_id[r] += ci; members[r].append((n, c))
with open(OUT / "origin_regions_proposal.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["origin_standard", "vung_xuat_xu", "so_dong_silver", "ghi_chu"])
    for n, c, ci in rows:
        if n: w.writerow([n, region(n), c, NOTE.get(n, "")])
out = []; P = out.append
P("# Mục 5 — Vùng xuất xứ (đề xuất)\n")
P(f"Silver {tot:,} dòng; identified {tot_id:,}. File đề xuất: `reports/silver_rerun_prep/origin_regions_proposal.csv` ({sum(1 for r in rows if r[0])} giá trị `origin_standard`).\n")
P("| Vùng | Dòng Silver | % | Dòng identified | % identified |\n|---|---|---|---|---|")
for k in ("Việt Nam", "Trung Quốc", "G7", "EU ngoài G7", "Khác", "Chưa xác định"):
    P(f"| {k} | {reg[k]:,} | {100*reg[k]/tot:.2f} | {reg_id[k]:,} | {100*reg_id[k]/tot_id:.2f} |")
P(f"\nĐộ phủ: dòng có vùng xếp được (không tính Chưa xác định) = {100*(tot-reg['Chưa xác định'])/tot:.2f}% Silver; {100*(tot_id-reg_id['Chưa xác định'])/tot_id:.2f}% identified.")
P("\nNước thuộc 'Khác' (nhiều dòng nhất, cần xem có đúng không): " + "; ".join(f"{n} ({c:,})" for n, c in members["Khác"][:25]))
P(f"\nSố giá trị `origin_standard` ở từng vùng: " + "; ".join(f"{k}: {len(v)}" for k, v in members.items()))
P("\nGiá trị không xếp được vào vùng cụ thể do không phải một nước (cần kiểm): " + "; ".join(f"`{n}` ({c:,})" for n, c in members["Khác"] if n and (len(n.split()) > 3 or n in ("không xác định", "toàn cầu", "châu âu", "châu á", "eu", "quốc tế"))) or "không có")
P("\nNước có ghi chú: " + "; ".join(f"{k}: {v}" for k, v in NOTE.items()))
P("\nHạn chế: vùng theo nước ghi trong ô xuất xứ (có thể là nước lắp ráp/đóng gói, không phải nước hãng); 'Chưa xác định' gồm dòng thiếu/không phân tích được xuất xứ; mốc G7/EU là thời điểm 2026 (Anh rời EU).")
(OUT / "t5_origin_regions.md").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))

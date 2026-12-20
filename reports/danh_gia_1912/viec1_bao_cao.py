"""Việc 1, bước 2: gộp kết quả tên hàng + loại hàng 2 phiên bản + ảnh hưởng của thay đổi luật sau 05/12 -> mat_hang_cu_moi.csv và kiem_tra_lo_du_lieu.md"""
import csv, json, subprocess
from collections import Counter, defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "reports/danh_gia_1912"
rows = list(csv.DictReader(open(OUT / "mat_hang_cu_moi.csv", encoding="utf-8-sig")))
old = json.load(open(OUT / "viec1_phan_loai_02_12.json")); new = json.load(open(OUT / "viec1_phan_loai_hien_hanh.json"))
rules = {r["ma_ho"]: r["nguon"] for r in csv.DictReader(open(ROOT / "config/loai_hang_rules.csv", encoding="utf-8-sig"))}
lech = defaultdict(lambda: [0, 0, set()])
for r in csv.DictReader(open(ROOT / "reports/loai_hang_v1/v7_lech_gia_theo_loai_hang.csv", encoding="utf-8-sig")):
    x = lech[r["ma_loai_hang"]]; x[0] += int(r["san_pham_bi_loai"]); x[1] += int(r["dong_identified_bi_loai"]); x[2].add(r["don_vi_goc"])
v7 = defaultdict(Counter)
for r in csv.DictReader(open(ROOT / "reports/loai_hang_v1/v7_doi_so_voi_v6.csv", encoding="utf-8-sig")):
    if r["loai_hang_v6"]: v7[r["loai_hang_v6"]]["roi_khoi_v6:" + r["nguyen_nhan"]] += 1
    if r["loai_hang_v7"]: v7[r["loai_hang_v7"]]["vao_v7:" + r["nguyen_nhan"]] += 1
def ho_of(ma):
    if not ma: return None
    for k in sorted(rules, key=len, reverse=True):
        if ma == k or ma.startswith(k + ".") or ma.startswith(k + "-"): return k
for r in rows:
    s = r["stt_vidu"]; ma = new[s]["ma"]; r["ma_loai_hang_hien_hanh"] = ma or ""; r["ma_loai_hang_02_12"] = old[s]["ma"] or ""
    r["loai_hang_doi_sau_0512"] = "co" if old[s]["ma"] != ma else "khong"
    ho = ho_of(ma); r["luat_ho"] = ho or ""; r["luat_nguon"] = rules.get(ho, "") if ho else ""
    l = lech.get(ma); r["v7_lech_gia_loai_san_pham"] = f"{l[0]} sản phẩm / {l[1]} dòng (đơn vị {','.join(sorted(l[2]))})" if l else ""
    r["v7_doi_so_voi_v6"] = "; ".join(f"{k}={v}" for k, v in v7.get(ma, {}).items()) if ma else ""
    r["cu_moi_nhi_phan"] = "mới" if r["cu_moi"] == "mới" else "cũ"   # không xác định xếp vào cũ (thận trọng)
fn = list(rows[0])
with open(OUT / "mat_hang_cu_moi.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fn); w.writeheader(); w.writerows(rows)
C = Counter(r["cu_moi"] for r in rows); C20 = Counter(r["cu_moi"] for r in rows if r["trong_bo_de_20"])
nv = sum(1 for r in rows if r["luat_nguon"] == "vidu"); nvk = [r for r in rows if r["luat_nguon"] != "vidu"]
aff = [r for r in rows if r["v7_lech_gia_loai_san_pham"] or r["v7_doi_so_voi_v6"]]
bulk = json.load(open(OUT / "viec1_tep_liet_ke_ca_bo.json"))
L = ["# Việc 1: kiểm tra quá khứ — mặt hàng nào đã \"lộ\" khi phát triển (ngày cắt: trước 05/12/2026)", "",
 "Chỉ đọc. Mã: `viec1_lo_du_lieu.py` (tìm tên), `phan_loai_2_phien_ban.py` + `viec1_bao_cao.py` (loại hàng hai phiên bản, ảnh hưởng thay đổi sau 05/12). Bảng chi tiết: `mat_hang_cu_moi.csv` (50 dòng, mỗi dòng có bằng chứng).", "",
 "## 1. Kết luận chính (quan sát)", "",
 f"1. **Cả bộ 50 dòng `vidu.xlsx` đã được dùng khi phát triển luật loại hàng, ở mức bộ đề.** `reports/loai_hang_v1/REPORT.md` ghi: \"48 luật nguồn `vidu` (mọi mặt hàng khác nhau trong `vidu.xlsx`)\"; `config/loai_hang_rules.csv` còn cột `nguon=vidu` cho {sum(1 for v in rules.values() if v=='vidu')} họ luật; `reports/loai_hang_v1/vidu_compare.md` đối chiếu cả 50 dòng (23/11/2026); `vidu.xlsx` được chạy lại ở v2 và v3 (`REPORT_v2.md`, `REPORT_v3.md`). Với {nv}/50 mặt hàng, họ luật của loại hàng được gán có nguồn `vidu`. Nên về mặt tổ chức, **không có mặt hàng nào trong 50 dòng là \"chưa từng thấy\" theo nghĩa nghiêm ngặt**; cột cũ/mới bên dưới chỉ đo mức lộ theo từng mặt hàng (tên xuất hiện ở ví dụ, test, báo cáo, commit), không đo mức lộ ở cấp họ luật.",
 f"2. **Theo từng mặt hàng (tên xuất hiện ở tệp git theo dõi trước 05/12, loại các tệp liệt kê cả bộ):** cũ {C['cũ']}, không xác định {C['không xác định']}, mới {C['mới']} (trong 50). Riêng 20 mặt hàng của `bo_de_20.xlsx`: cũ {C20['cũ']}, không xác định {C20['không xác định']}, mới {C20['mới']}.",
 "3. **Mã loại hàng gán cho 50 tên không đổi từ 02/12 (commit `8767eee`) đến nay** (so sánh hai bản `src/`+`config/`: 0/50 khác). Các thay đổi luật sau 05/12 không đổi việc gán loại hàng của bộ 50; chúng đổi **tập sản phẩm trong loại hàng** (luật lệch giá v7, luật 2 tên hứa) và tên hiển thị (xem mục 4).", "",
 "## 2. Định nghĩa phân loại", "",
 "- Khớp: tên hàng của bệnh viện (NFC, chữ thường), cả cụm, ranh giới từ, trong nội dung mọi tệp git theo dõi ở các commit có ngày tác giả trước 05/12/2026 00:00 (+07), thuộc `config/ src/ sql/ docs/ reports/ tests/ powerbi/ scripts/ README.md`; cộng thông điệp commit.",
 f"- Loại tệp liệt kê cả bộ (một tệp khớp ≥ 8 mặt hàng khác nhau, vì nó chỉ là đầu vào hay bảng kết quả của chính bộ đề, không phải ví dụ riêng của mặt hàng): {len(bulk['bulk_tracked'])} tệp theo dõi và {len(bulk['bulk_untracked'])} tệp chưa commit (danh sách ở `viec1_tep_liet_ke_ca_bo.json`).",
 "- **cũ**: có khớp ở tệp theo dõi thuộc `tests/ docs/ reports/ powerbi/` hoặc trong thông điệp commit, hoặc tên ≥ 2 từ khớp ở `config/ src/ sql/`.",
 "- **không xác định**: chỉ khớp ở tệp `config/ src/ sql/` với tên một từ (có thể là nhắc chung, không phải ví dụ), hoặc chỉ khớp ở tệp CHƯA commit (ngày chỉ có mtime, không đáng tin).",
 "- **mới**: không khớp ở đâu.",
 "- `cu_moi_nhi_phan` (dùng để phân tầng ở Việc 2–5): \"không xác định\" xếp vào **cũ** (thận trọng: giả định đã lộ). Đây là lựa chọn của trợ lý, chủ dự án có thể đổi.", "",
 "## 3. Giới hạn của phép kiểm", "",
 "- Lịch sử git chỉ có 65 commit, trong đó 23–29/11 gộp thành vài commit lớn ngày 29/11 (ví dụ `38ad878`): **ngày commit không phải ngày viết**. Bằng chứng \"sau 05/12\" dựa trên ngày commit có thể muộn hơn ngày làm thật (v7 làm 06/12, commit 11/12).",
 "- Nhiều tên là danh từ chung (`Dung dịch rửa`, `Amylase`, `Cholesterol`): khớp có thể do chính dữ liệu Silver (tệp mẫu `reports/*/sample*.csv`, `config/product_group_rules.json`) chứa tên đó, không phải do ai lấy bộ đề ra làm ví dụ. Cột `bang_chung_theo_doi` cho từng đường dẫn để chủ dự án tự xét.",
 "- Không thấy dấu vết ≠ chưa từng thấy: tên có thể đã được xem trong cuộc trò chuyện với trợ lý hay trên màn hình mà không lưu vào tệp.",
 "- Tệp chưa commit: ngày lấy mtime của tệp (có thể bị ghi đè khi sao chép).", "",
 "## 4. Thay đổi luật SAU 05/12 và mặt hàng bị ảnh hưởng", "",
 "Commit chạm `config/ src/ sql/` từ 05/12 (ngày commit): `2073057`, `630ef4d` (08/12, chuẩn NFC cột hiển thị/tìm kiếm), `82f0dbc` (11/12, loại hàng v7 + cấu hình tên hiển thị + cột mới), `d4e4c44` (12/12, chỉ đổi chữ mô tả), `608f5d6` (13/12, tên nhóm N01–N09). Theo `docs/progress.md`, công việc thật: v7 06/12, tên hiển thị v2 07/12, sửa sau chấm 07/12 tối, NFC 08/12, tên nhóm 12/12; lượt Silver+Gold chạy lại 13/12.", "",
 "| Thay đổi | Tác động tới 50 mặt hàng | Bằng chứng |", "|---|---|---|",
 f"| Gán loại hàng (mọi thay đổi `src/loai_hang*.py`, `config/loai_hang_*.csv`) | 0/50 đổi mã loại hàng | `phan_loai_2_phien_ban.py` chạy ở `8767eee` và HEAD |",
 f"| Luật lệch giá v7 (`loai_hang_gia.py`) loại sản phẩm khỏi loại hàng | {sum(1 for r in rows if r['v7_lech_gia_loai_san_pham'])}/50 mặt hàng thuộc loại hàng có sản phẩm bị loại: " + ", ".join(sorted({r['ma_loai_hang_hien_hanh'] for r in rows if r['v7_lech_gia_loai_san_pham']})) + " | `reports/loai_hang_v1/v7_lech_gia_theo_loai_hang.csv` (số đo 06/12, trước \"sửa sau chấm\" 07/12 làm 161→123 sản phẩm; chưa tính lại cho bản cuối: **không xác định** chính xác từng cặp) |",
 f"| Luật 2 \"tên hứa\" (`loai_hang_hua.py`) thêm sản phẩm vào loại hàng | {sum(1 for r in rows if 'vao_v7' in r['v7_doi_so_voi_v6'])}/50 mặt hàng thuộc loại hàng có sản phẩm mới | `v7_doi_so_voi_v6.csv` |",
 "| Tên hiển thị v2, NFC, tên nhóm | không đổi giá hay tập dòng của mặt hàng; đổi chữ hiển thị và cột tìm kiếm (ảnh hưởng ô tìm Power BI, không ảnh hưởng thống kê giá theo loại hàng) | `docs/progress.md` các mục 07/12, 08/12, 12/12 |", "",
 "Chi tiết từng mặt hàng ở các cột `v7_lech_gia_loai_san_pham`, `v7_doi_so_voi_v6` của `mat_hang_cu_moi.csv`.", "",
 "## 5. Bảng 50 mặt hàng", "", "| STT | Tên | Trong 20 | Cũ/mới | Nhị phân | Loại hàng | Luật nguồn | Bằng chứng (tệp theo dõi, rút gọn) |", "|---|---|---|---|---|---|---|---|"]
for r in rows:
    L.append(f"| {r['stt_vidu']} | {r['ten_hang']} | {r['trong_bo_de_20']} | {r['cu_moi']} | {r['cu_moi_nhi_phan']} | {r['ma_loai_hang_hien_hanh'] or '(không có)'} | {r['luat_nguon']} | {r['bang_chung_theo_doi'][:110].replace('|','/')} |")
(OUT / "kiem_tra_lo_du_lieu.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(C, C20, nv, len(aff), [r['stt_vidu'] for r in nvk])
print(Counter(r['cu_moi_nhi_phan'] for r in rows), Counter(r['cu_moi_nhi_phan'] for r in rows if r['trong_bo_de_20']))

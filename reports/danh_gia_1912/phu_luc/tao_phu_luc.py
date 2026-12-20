"""Dựng phụ lục tái lập: seed và danh sách khóa của MỌI mẫu dùng trong báo cáo (mẫu cũ và mẫu mới), các tệp nhãn đã chấm, bản PDF hướng dẫn chấm. CHỈ ĐỌC các tệp có sẵn; seed lấy từ mã nguồn tạo mẫu (cột `nguon_seed`).
Chạy: .venv-docker/bin/python reports/danh_gia_1912/phu_luc/tao_phu_luc.py"""
import csv, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; PL = Path(__file__).resolve().parent
(PL / "khoa").mkdir(exist_ok=True); (PL / "nhan_da_cham").mkdir(exist_ok=True)
R = "reports/"
# (mã mẫu, mô tả, tệp mẫu, cột khóa, seed, nguồn seed, tệp nhãn (None nếu chưa chấm), người chấm, bảng trong báo cáo)
M = [
 ("M01_100_doc_lap", "Mẫu 100 dòng chấm độc lập (19/12): hàng tương tự, 43 mặt hàng", R + "danh_gia_1912/khoa_mau.csv", "fact_id", "20261219", "danh_gia_1912/viec2_mau_cham.py (SEED)", [R + "danh_gia_1912/da_cham_mau_cham_doc_lap_nguoi_1.xlsx", R + "danh_gia_1912/da_cham_mau_cham_doc_lap_nguoi_2.xlsx", R + "danh_gia_1912/ket_qua_cham/thong_nhat.csv"], "hai người chấm độc lập, thống nhất 7 dòng lệch", "REPORT mục 2"),
 ("M02_92_kiem_thu_20", "Mẫu dòng trúng thầu của kiểm thử 20 mặt hàng (rút 5 dòng/mặt hàng, 138 dòng; 92 dòng được chấm)", R + "kich_ban_kiem_thu/mau_cham_100.csv", "fact_id", "20261205 (random.Random(f'{SEED}-{stt}'))", "kich_ban_kiem_thu/kiem_thu_20.py dòng 25, 192", R + "kich_ban_kiem_thu/mau_cham_100_da_cham.csv", "Claude chấm sơ bộ, sinh viên duyệt lại", "REPORT mục 2 (ví dụ), kiểm thử 20"),
 ("M03_loai_hang_v1", "Mẫu soát loại hàng v1 (60 cặp sản phẩm → loại hàng)", R + "loai_hang_v1/sample_to_review.csv", "product_key", "20261123", "loai_hang_v1/common.py dòng 10; sample_to_review.py", None, "sinh viên chấm trực tiếp (nhãn ghi trong tệp mẫu)", "REPORT_v1"),
 ("M04_loai_hang_v2", "Mẫu soát v2", R + "loai_hang_v1/sample_to_review_v2.csv", "comparison_key", "20261124", "loai_hang_v1/evaluate_v2.py dòng 97", R + "loai_hang_v1/sample_to_review_v2_claude.csv", "Claude chấm sơ bộ, sinh viên duyệt lại", "REPORT_v2"),
 ("M05_loai_hang_v3", "Mẫu soát v3", R + "loai_hang_v1/sample_to_review_v3.csv", "comparison_key", "20261125 (và 20261126 cho phần rút bổ sung)", "loai_hang_v1/evaluate_v3.py dòng 133, 211", R + "loai_hang_v1/sample_to_review_v3_claude.csv", "Claude chấm sơ bộ, sinh viên duyệt lại", "REPORT_v3"),
 ("M06_loai_hang_v4", "Mẫu soát v4", R + "loai_hang_v1/sample_to_review_v4.csv", "comparison_key", "20261127 (20261125 + 2)", "loai_hang_v1/evaluate_v4.py dòng 272", R + "loai_hang_v1/sample_to_review_v4_claude.csv", "Claude chấm sơ bộ, sinh viên duyệt lại", "REPORT_v4"),
 ("M07_loai_hang_v5", "Mẫu soát v5", R + "loai_hang_v1/sample_to_review_v5.csv", "comparison_key", "20261129", "loai_hang_v1/evaluate_v5.py dòng 329", R + "loai_hang_v1/sample_to_review_v5_claude.csv", "Claude chấm sơ bộ, sinh viên duyệt lại", "REPORT_v5"),
 ("M08_loai_hang_v6", "Mẫu soát v6", R + "loai_hang_v1/sample_to_review_v6.csv", "comparison_key", "20261130", "loai_hang_v1/evaluate_v6.py dòng 224", R + "loai_hang_v1/sample_to_review_v6_claude.csv", "Claude chấm sơ bộ, sinh viên duyệt lại", "REPORT_v6"),
 ("M09_loai_hang_v7", "Mẫu soát v7 (30 cặp)", R + "loai_hang_v1/sample_to_review_v7.csv", "comparison_key", "20261206", "loai_hang_v1/v7_common.py dòng 16; v7_evaluate.py dòng 308", R + "loai_hang_v1/sample_to_review_v7_cham.csv", "Claude chấm sơ bộ, sinh viên duyệt lại", "REPORT_v7"),
 ("M10_lech_gia_v7", "Mẫu luật lệch giá v7 (20 sản phẩm bị loại)", R + "loai_hang_v1/v7_lech_gia_sample.csv", "comparison_key", "20261206", "loai_hang_v1/v7_evaluate.py dòng 132", R + "loai_hang_v1/v7_lech_gia_sample_cham.csv", "Claude chấm sơ bộ, sinh viên duyệt lại", "REPORT_v7, mục luật lệch giá"),
 ("M11_ten_hien_thi", "Mẫu soát tên hiển thị v2 (60 giá trị: hãng, model, tên)", R + "display_names_v2/mau_soat.csv", "gia_tri_goc", "20261206", "display_names_v2/kiem_sau.py dòng 24, 90", R + "display_names_v2/mau_soat_cham.csv", "Claude chấm sơ bộ, sinh viên duyệt lại", "REPORT tên hiển thị v2"),
 ("M12_ten_hien_thi_da_doi", "Mẫu tên hiển thị đã đổi so với cũ", R + "display_names_v2/mau_soat_da_doi.csv", "gia_tri_goc", "20261206", "display_names_v2/kiem_sau.py dòng 121", R + "display_names_v2/mau_soat_da_doi_cham.csv", "Claude chấm sơ bộ, sinh viên duyệt lại", "REPORT tên hiển thị v2"),
 ("M13_dinh_danh_v1", "Mẫu độ chính xác định danh (31/10)", R + "accuracy_sample_v1/sample_to_review.csv", "id", "20261031", "accuracy_sample_v1/draw_sample.py dòng 12", None, "Claude chấm sơ bộ, sinh viên duyệt lại", "chương định danh"),
 ("M14_dinh_danh_v2", "Mẫu độ chính xác định danh v2 (15/11, 100 dòng)", R + "accuracy_sample_identity_v2/sample_reviewed.csv", "source_id", "20261115", "accuracy_sample_identity_v2/draw_sample.py dòng 31", R + "accuracy_sample_identity_v2/sample_reviewed.csv", "Claude chấm sơ bộ, sinh viên duyệt lại", "chương định danh, độ chính xác 98,8%"),
]
rows = []
for ma, mo_ta, f, col, seed, nguon, nhan, ai, bang in M:
    src = ROOT / f
    ks = [r[col] for r in csv.DictReader(open(src, encoding="utf-8-sig")) if r[col].strip()] if src.exists() and col in next(csv.reader(open(src, encoding="utf-8-sig"))) else []
    with open(PL / "khoa" / f"{ma}_khoa.csv", "w", newline="", encoding="utf-8-sig") as o:
        w = csv.writer(o); w.writerow([col]); [w.writerow([k]) for k in ks]
    nh = []
    for nhan_f in ([nhan] if isinstance(nhan, str) else (nhan or [])):
        if (ROOT / nhan_f).exists() and Path(nhan_f).name != Path(f).name:
            shutil.copy2(ROOT / nhan_f, PL / "nhan_da_cham" / Path(nhan_f).name); nh.append("nhan_da_cham/" + Path(nhan_f).name)
        elif nhan_f: nh.append(f"(nhãn nằm trong chính tệp mẫu) {f}")
    nh = "; ".join(nh)
    rows.append([ma, mo_ta, f, col, len(ks), seed, nguon, f"khoa/{ma}_khoa.csv", nh, ai, bang])
with open(PL / "seed_va_mau.csv", "w", newline="", encoding="utf-8-sig") as o:
    w = csv.writer(o); w.writerow(["ma_mau", "mo_ta", "tep_mau_goc", "cot_khoa", "so_khoa", "seed", "nguon_seed", "tep_khoa", "tep_nhan", "nguoi_cham", "bang_trong_bao_cao"]); w.writerows(rows)
for f in ("mau_cham_doc_lap_nguoi_1.xlsx", "mau_cham_doc_lap_nguoi_2.xlsx", "khoa_mau.csv", "huong_dan_cham.md", "huong_dan_cham_de_hieu.pdf", "bang_thuat_ngu.pdf", "bo_de_50.xlsx", "bo_de_50_ngoai_mau.xlsx"):
    shutil.copy2(PL.parent / f, PL / f)
print(len(rows), "mẫu;", sum(r[4] for r in rows), "khóa")

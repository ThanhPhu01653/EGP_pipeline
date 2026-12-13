"""Các sửa CONFIG của loại hàng v7 (06/12), chia hai nhóm để đo riêng từng phần (v7_evaluate.py dựng cấu hình trung gian từ cấu hình v6 trong git):
  luat2 = ràng buộc 'tên hứa thì luật đòi' (reports/loai_hang_v1/v7_hua_thuoc_tinh.csv): gỗ, ATCC, kim luồn, ngân hàng máu, HDL/LDL/Urea/Anti-D/COMBO đổi tên, citrate, acetylene;
  mau   = hai lỗi mẫu v6: số 5 (Glycated Albumin -> chất GA riêng) và số 24 ('máu' vào mẫu loại mẫu huyết thanh).
Thay thế đúng chuỗi (assert đúng số lần xuất hiện, giữ BOM và CRLF). Không sửa code ở đây (khớp cụm dài nhất và 'acc:' là sửa code ở src/loai_hang.py).
Chạy MỘT lần trên config v6:  .venv-docker/bin/python reports/loai_hang_v1/v7_apply_config.py     (đã chạy 06/12; chạy lại sẽ dừng vì chuỗi cũ không còn)"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

LAW2 = {
    "loai_hang_rules.csv": [
        # (b): tên hứa 'gỗ', nhóm có và không có 'gỗ' chênh 82,7 lần giá -> luật đòi 'gỗ' (acc: = đúng chữ có dấu; 'go' = viết không dấu)
        ("DE-LUOI,Đè lưỡi gỗ,de luoi,,\"Dụng cụ phẫu thuật, thủ thuật\",20,0,,tan_suat,,,vat_tu_chung,",
         "DE-LUOI,Đè lưỡi gỗ,de luoi; acc:gỗ|go,,\"Dụng cụ phẫu thuật, thủ thuật\",20,0,,tan_suat,\"v7 06/12 (luật 2): tên hứa 'gỗ' nên luật đòi 'gỗ'; nhóm có 'gỗ' (trung vị 266 đ) và không có (22.000 đ) chênh 82,7 lần giá (v7_hua_thuoc_tinh.csv). Tên không ghi 'gỗ' thì không gán (quyết định 23/11)\",,vat_tu_chung,"),
        # (a): tên hứa ATCC nhưng luật không đòi ATCC ('Chủng vi khuẩn E. coli' bị gán 'Chủng chuẩn Escherichia coli ATCC', mẫu v6 số 10); chênh giá 1,18 lần < 3
        ("ATCC,Chủng chuẩn ATCC,chung,,Vật tư phòng xét nghiệm,20,0,Chủng chuẩn {chung} ATCC,vidu,,,vi_sinh,",
         "ATCC,Chủng vi sinh,chung,,Vật tư phòng xét nghiệm,20,0,Chủng vi sinh {chung},vidu,\"v7 06/12 (luật 2): đổi tên từ 'Chủng chuẩn ATCC' vì luật không đòi ATCC; chênh giá có/không ATCC 1,18 lần < 3 (v7_hua_thuoc_tinh.csv)\",,vi_sinh,"),
        # (a): 'tĩnh mạch' không được luật đòi; chênh giá 1,49 lần < 3
        ("KIM-LUON,Kim luồn tĩnh mạch,kim luon,,N03,20,0,Kim luồn tĩnh mạch {co},tan_suat,Mỗi cỡ G là một loại hàng; tên liệt kê nhiều cỡ hoặc cỡ chưa khai báo không được gán.,,vat_tu_chung,",
         "KIM-LUON,Kim luồn,kim luon,,N03,20,0,Kim luồn {co},tan_suat,\"Mỗi cỡ G là một loại hàng; tên liệt kê nhiều cỡ hoặc cỡ chưa khai báo không được gán. v7 06/12 (luật 2): bỏ 'tĩnh mạch' khỏi tên vì luật không đòi; chênh giá 1,49 lần < 3.\",,vat_tu_chung,"),
        # (a): 'ngân hàng' không được luật đòi (luật đòi LISS / định nhóm / nhóm máu / Rhesus / bệnh nhân); không có bằng chứng giá
        ("NHM-PHALOANG,Dung dịch pha loãng hồng cầu ngân hàng máu,",
         "NHM-PHALOANG,\"Dung dịch pha loãng hồng cầu (LISS, định nhóm máu)\","),
        # (b'): tên 'acetylene' nhưng mẫu chỉ khớp 'acetylen' nguyên từ
        ("KHI-ACETYLEN,Bình khí acetylene,acetylen|acetylence|axetylen,,",
         "KHI-ACETYLEN,Bình khí acetylene,acetylen|acetylene|acetylence|axetylen,,"),
    ],
    "loai_hang_truc.csv": [
        ("SH,chat,Chất phân tích,HDL,HDL-Cholesterol,hdl,ldl,0,,0,,",
         "SH,chat,Chất phân tích,HDL,HDL,hdl,ldl,0,,0,v7 06/12 (luật 2): bỏ 'Cholesterol' khỏi tên vì luật không đòi; chênh giá 2 lần < 3,"),
        ("SH,chat,Chất phân tích,LDL,LDL-Cholesterol,ldl,hdl,0,,0,,",
         "SH,chat,Chất phân tích,LDL,LDL,ldl,hdl,0,,0,v7 06/12 (luật 2): bỏ 'Cholesterol' khỏi tên vì luật không đòi; chênh giá 1 lần < 3,"),
        ("SH,chat,Chất phân tích,UREA,Urea (BUN),urea,uric|urease|nuoc tieu|%|agar|moi truong,0,,0,,",
         "SH,chat,Chất phân tích,UREA,Urea,urea,uric|urease|nuoc tieu|%|agar|moi truong,0,,0,v7 06/12 (luật 2): bỏ '(BUN)' khỏi tên vì luật không đòi; chênh giá 1.7 lần < 3,"),
        # 'kết hợp' không được luật đòi (luật đòi kháng nguyên VÀ kháng thể); không có bằng chứng giá (không cặp nào đủ dòng cả hai nhóm). 9 dòng mẫu của 3 họ
        ("kết hợp (kháng nguyên + kháng thể)", "kháng nguyên + kháng thể", 9),
        ("NM,khang_the,Kháng thể,D,Anti-D (Rh),anti d|anti-d,,0,,0,,",
         "NM,khang_the,Kháng thể,D,Anti-D,anti d|anti-d,,0,,0,v7 06/12 (luật 2): bỏ '(Rh)' khỏi tên vì luật không đòi; chênh giá 1.6 lần < 3,"),
        ("ONG-NGHIEM,chat,Chất chống đông / loại,CITRAT,citrate,citrat,,0,,0,,",
         "ONG-NGHIEM,chat,Chất chống đông / loại,CITRAT,citrate,citrat|citrate,,0,,0,v7 06/12 (luật 2): tên 'citrate' nhưng mẫu chỉ khớp 'citrat' nguyên từ; thêm cách viết citrate,"),
    ],
}

MAU = {
    "loai_hang_truc.csv": [
        # mẫu v6 số 24: 'máu' (đúng chữ có dấu; không dùng 'mau' vì trùng 'mẫu', 'màu', 'MAU = micro albumin urine') và 'whole blood'
        ("SH,loai_mau,Loại mẫu,HUYET_THANH,huyết thanh/huyết tương,huyet thanh|huyet tuong|serum|plasma,",
         "SH,loai_mau,Loại mẫu,HUYET_THANH,huyết thanh/huyết tương,huyet thanh|huyet tuong|serum|plasma|whole blood|acc:máu,"),
        # mẫu v6 số 5: Glycated Albumin là chất riêng; cụm dài hơn thắng (Albumin nằm trong cụm này) nên không còn gán Albumin
        ("SH,chat,Chất phân tích,ALB,Albumin,albumin,",
         "SH,chat,Chất phân tích,GA,Glycated Albumin,glycated albumin|glycosylated albumin|glycoalbumin,,0,,0,\"v7 06/12 (mẫu v6 số 5): Glycated Albumin (GA) là chất phân tích riêng (chỉ thị đường huyết 2-3 tuần), không phải Albumin; khớp cụm dài nhất\",\r\nSH,chat,Chất phân tích,ALB,Albumin,albumin,"),
    ],
}

GROUPS = {"luat2": LAW2, "mau": MAU}


def apply(cfg_dir, groups=("luat2", "mau")):
    """Áp các nhóm sửa lên một thư mục config v6 (trên bản sao hoặc /project/config)."""
    cfg_dir = Path(cfg_dir)
    for g in groups:
        for name, pairs in GROUPS[g].items():
            p = cfg_dir / name
            text = p.read_bytes().decode("utf-8")
            for pair in pairs:
                old, new = pair[0], pair[1]
                want = pair[2] if len(pair) > 2 else 1
                assert text.count(old) == want, f"{name}: '{old[:60]}' xuất hiện {text.count(old)} lần, cần {want}"
                text = text.replace(old, new)
            p.write_bytes(text.encode("utf-8"))


if __name__ == "__main__":
    apply(ROOT / "config")
    print("xong")

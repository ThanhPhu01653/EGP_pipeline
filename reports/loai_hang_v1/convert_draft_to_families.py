"""Chuyển 126 luật nháp (reports/loai_hang_v1/loai_hang_rules_draft.csv) sang định dạng HỌ HÀNG + TRỤC THUỘC TÍNH (quyết định 23/11).
Chạy MỘT LẦN để sinh config/loai_hang_rules.csv (họ), config/loai_hang_truc.csv (trục và giá trị), config/loai_hang_phu_kien.csv (từ chỉ phụ kiện)
và reports/loai_hang_v1/crosswalk_draft_to_new.csv (luật nháp -> loại hàng mới, để đo "đổi loại hàng"). Sau đó SỬA TRỰC TIẾP CÁC FILE config/, không sửa script này.

Định dạng: xem đầu src/loai_hang.py. Thêm biến thể mới = thêm dòng ở loai_hang_truc.csv (hoặc họ mới), KHÔNG viết ngoại lệ trong code.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HC, LAB, DC, MAY, FILM, KHI, LK = ("Hóa chất, sinh phẩm xét nghiệm", "Vật tư phòng xét nghiệm", "Dụng cụ phẫu thuật, thủ thuật", "Máy, thiết bị y tế",
                                   "Phim, giấy in", "Khí y tế", "Linh kiện, phụ kiện máy")
N01, N03, N05, N07 = "N01", "N03", "N05", "N07"
FAM, AX, CROSS = [], [], []


def F(ma, ten, req="", exc="", nhom="", prio=20, nguon="tan_suat", mau_ten="", phu_kien=0, note=""):
    FAM.append(dict(ma_ho=ma, ten_ho=ten, tu_bat_buoc=req, tu_loai_tru=exc, nhom_hang=nhom, uu_tien=prio, cho_phep_tu_dau_ten=phu_kien, mau_ten=mau_ten, nguon=nguon, ghi_chu=note, duyet=""))


def A(ma_ho, ma_truc, ten_truc, values):
    """values: (ma, ten, nhan, loai_tru, mac_dinh). Một giá trị có thể có nhiều dòng (nhận diện bằng một TRONG các dòng): truyền list các (nhan, loai_tru)."""
    for v in values:
        ma, ten = v[0], v[1]
        pats = v[2] if isinstance(v[2], list) else [(v[2], v[3] if len(v) > 3 else "")]
        default = v[4] if len(v) > 4 else 0
        for nhan, loai in pats:
            AX.append(dict(ma_ho=ma_ho, ma_truc=ma_truc, ten_truc=ten_truc, ma_gia_tri=ma, ten_gia_tri=ten, mau_nhan_dien=nhan, mau_loai_tru=loai, mac_dinh=default, ghi_chu=""))


def X(old, ma_ho, *vals):          # crosswalk: luật nháp -> loại hàng mới
    for o in ([old] if isinstance(old, str) else old):
        CROSS.append((o, ".".join((ma_ho,) + vals) if ma_ho else ""))


# ---------------- Hóa chất sinh hóa theo chất phân tích × vai trò ----------------
IVD_EXC = "kem chat|kem theo|di kem|moi truong|tien xu ly|ly giai|test nhanh|que thu|strip|huyet hoc"
F("SH", "Hóa chất sinh hóa theo chất phân tích", "", IVD_EXC, HC, 20, "vidu", "{vai_tro} {chat}",
  note="Mỗi chất phân tích × vai trò (thuốc thử / chất hiệu chuẩn / chất kiểm chuẩn / dung dịch rửa / pha loãng). Đơn vị gốc KHÔNG nằm trong loại hàng: thống kê theo (loại hàng, đơn vị gốc).")
ANALYTES = [  # (mã, tên, nhận diện, loại trừ)
    ("HDL", "HDL-Cholesterol", "hdl", "ldl"), ("LDL", "LDL-Cholesterol", "ldl", "hdl"),
    ("TRIG", "Triglycerides", "triglyceride|triglycerides|trigliceri|triglyceryd", "cholesterol"),
    ("CHOL", "Cholesterol toàn phần", "cholesterol", "hdl|ldl|non hdl|triglycerid|lipoprotein|apo"),
    ("GLU", "Glucose", "glucose", "%|truyen|tiem|que|strip|test nhanh|may do|dextrose|nacl|natri|hba1c|6 phosphate|g6pd|dung dich glucose|dung nap|tolerance"),
    ("CREA", "Creatinine", "creatinin|creatinine", "cystatin|nuoc tieu|clearance|kinase|ck mb"),
    ("UREA", "Urea (BUN)", "urea", "uric|urease|nuoc tieu|%|agar|moi truong"), ("URIC", "Uric acid", "uric|acid uric", ""),
    ("AST", "AST (GOT)", "ast|got|asat|aspartate", "alt|gpt|alat"), ("ALT", "ALT (GPT)", "alt|gpt|alat|alanine", "ast|got|asat"),
    ("GGT", "GGT (Gamma GT)", "ggt|gama gt|gamma gt|g-gt|glutamyl|gama glutamyl", ""), ("AMY", "Amylase", "amylase", "lipase"),
    ("CK", "CK-NAC (Creatine kinase)", "ck-nac|ck nac|creatin kinase|creatine kinase|ck total", "mb"),
    ("ALB", "Albumin", "albumin", "%|truyen|tiem|micro|nieu|globulin|nguoi|human"), ("TP", "Protein toàn phần", "protein toan phan|total protein|protein tp", "nieu"),
    ("BILT", "Bilirubin toàn phần", "bilirubin toan phan|total bilirubin|bilirubin total|bilirubin tp|t-bil|tbil", "truc tiep|direct"),
    ("BILD", "Bilirubin trực tiếp", "bilirubin truc tiep|direct bilirubin|bilirubin direct|d-bil|dbil", "toan phan|total"),
    ("CA", "Calcium", "calcium|canxi", "%|clorid|clorua|chloride|gluconat|tiem|truyen|vien|sua|dong mau|khu"),
    ("CRP", "CRP", "crp", "test nhanh|que|hs crp|hs-crp"), ("HBA1C", "HbA1c", "hba1c|hemoglobin a1c|hemoglobin glycosyl", "dien cuc|cot"),
]
A("SH", "chat", "Chất phân tích", [(m, t, n, e) for m, t, n, e in ANALYTES])
A("SH", "vai_tro", "Vai trò", [
    ("THUOC_THU", "Thuốc thử", "", "", 1),
    ("HIEU_CHUAN", "Chất hiệu chuẩn", "chat hieu chuan|hieu chuan|calibrator|calib|cal|chat chuan|huyet thanh chuan", ""),
    ("KIEM_CHUAN", "Chất kiểm chuẩn", "control|chat kiem|noi kiem|chat chung|kiem soat chat luong|kiem chuan|qc|chat kiem tra|vat lieu kiem soat|ngoai kiem", ""),
    ("RUA", "Dung dịch rửa", "dung dich rua|rua", ""), ("PHA_LOANG", "Dung dịch pha loãng", "pha loang", "")])
for code, *_ in ANALYTES:
    X([f"SH-{code}-ML", f"SH-{code}-TEST"], "SH", code, "THUOC_THU")
# Chất hiệu chuẩn / kiểm chuẩn đa thông số (quyết định 2a)
F("SH-DTS", "Chất hiệu chuẩn / kiểm chuẩn sinh hóa đa thông số", "", IVD_EXC + "|hdl|ldl|cholesterol|triglycerid|glucose|creatinin|urea|uric|ast|alt|ggt|amylase|albumin|bilirubin|calcium|crp|hba1c", HC, 25, "vidu",
  "{vai_tro} sinh hóa đa thông số", note="Tên có dấu hiệu đa thông số/multi/nhiều chỉ số, hoặc không nêu chất phân tích (tên chỉ là 'chất hiệu chuẩn ...'). Chất khác (Free T4, AFP...) KHÔNG gán.")
A("SH-DTS", "vai_tro", "Vai trò", [("HIEU_CHUAN", "Chất hiệu chuẩn", "chat hieu chuan|hieu chuan|calibrator|calib|cal|chat chuan|huyet thanh chuan", ""),
                                    ("KIEM_CHUAN", "Chất kiểm chuẩn", "control|chat kiem|noi kiem|chat chung|kiem soat chat luong|kiem chuan|qc|chat kiem tra|vat lieu kiem soat|ngoai kiem", "")])
BARE = ("re:^(?:hoa chat |dung dich |chat )?(?:chat hieu chuan|hieu chuan|calibrator|calib|kiem chuan|control|noi kiem|chat chuan|chat kiem tra)"
        "(?: (?:xet nghiem|sinh hoa|muc \\d+|level \\d+|\\d+|[nph]))*$")
A("SH-DTS", "pham_vi", "Phạm vi", [("DA_THONG_SO", "đa thông số", [("da thong so|multi|nhieu chi so|nhieu thong so|multi-analyte|multianalyte|sinh hoa thuong quy|thuong quy", ""), (BARE, "")])])
X("SH-CAL-ML", "SH-DTS", "HIEU_CHUAN", "DA_THONG_SO"); X("SH-CTL-ML", "SH-DTS", "KIEM_CHUAN", "DA_THONG_SO")

# ---------------- Huyết học ----------------
F("HH", "Dung dịch/chất cho máy huyết học", "huyet hoc|hong cau|hgb", "hieu chuan|calib", HC, 20, "vidu", "{vai_tro} máy huyết học")
A("HH", "vai_tro", "Vai trò", [("PHA_LOANG", "Dung dịch pha loãng", "pha loang", ""), ("LY_GIAI", "Dung dịch ly giải hồng cầu", "ly giai", ""),
                               ("RUA", "Dung dịch rửa", "rua", ""), ("KIEM_CHUAN", "Chất kiểm chuẩn", "control|chat kiem|noi kiem|kiem soat chat luong|kiem chuan", "")])
X("HH-PL-ML", "HH", "PHA_LOANG"); X("HH-LG-ML", "HH", "LY_GIAI"); X("HH-RUA-ML", "HH", "RUA"); X("HH-CTL-ML", "HH", "KIEM_CHUAN")

# ---------------- Sinh học phân tử ----------------
F("PCR-TC", "Bộ tách chiết DNA/RNA", "tach chiet; dna|rna|acid nucleic|axit nucleic|nucleic", "", HC, 20, "vidu", "Bộ tách chiết DNA/RNA {cach}")
A("PCR-TC", "cach", "Cách tách chiết", [("TU_DONG", "tự động", "tu dong|automated|automatic|magnetic|hat tu", ""), ("THU_CONG", "thủ công", "thu cong|manual|cot ly tam|spin column", "")])
X("PCR-TC-TD", "PCR-TC", "TU_DONG"); X("PCR-TC-TC", "PCR-TC", "THU_CONG")
F("PCR-HBV", "Định lượng DNA virus viêm gan B (HBV DNA)", "hbv|viem gan b; dna|pcr|real time|realtime", "test nhanh|hbsag|elisa|que|tach chiet|hbeag|hbeab|hbsab|hbcab|hcv|viem gan c", HC, 20, "vidu")
F("PCR-HCV", "Định lượng RNA virus viêm gan C (HCV RNA)", "hcv|viem gan c; rna|pcr|real time|realtime", "test nhanh|elisa|que|tach chiet|anti|hbv|viem gan b", HC, 20)
X("PCR-HBV-DNA", "PCR-HBV"); X("PCR-HCV-RNA", "PCR-HCV"); X("PCR-COVID", "")

# ---------------- Test nhanh, nhóm máu, que thử ----------------
RAPID = "test nhanh|nhanh|rapid|que thu|cassette|khay thu"
F("TN-HIV", "Test nhanh HIV", f"hiv; {RAPID}", "elisa|dinh luong|pcr|western", HC); X("TN-HIV", "TN-HIV")
F("TN-HBSAG", "Test nhanh HBsAg (viêm gan B)", f"hbsag; {RAPID}", "elisa|dinh luong|pcr|hbeag|hbsab", HC); X("TN-HBSAG", "TN-HBSAG")
F("TN-HCV", "Test nhanh anti-HCV (viêm gan C)", f"hcv; {RAPID}", "elisa|dinh luong|pcr|rna|viem gan b", HC); X("TN-HCV", "TN-HCV")
F("TN-GM", "Test nhanh giang mai (Syphilis)", f"giang mai|syphilis|tpha|rpr; {RAPID}", "elisa|pcr", HC); X("TN-GM", "TN-GM")
MUC_TIEU = lambda: [("KHANG_NGUYEN", "kháng nguyên", "khang nguyen|antigen|ns1|ag", "khang the|antibody|igg|igm|combo"),
                    ("KHANG_THE", "kháng thể", "khang the|antibody|igg|igm", "khang nguyen|antigen|ns1|combo"),
                    ("COMBO", "kết hợp (kháng nguyên + kháng thể)", [("combo", ""), ("khang the; khang nguyen", ""), ("ns1; igg|igm|khang the", ""), ("antigen; antibody", "")])]
F("TN-DENGUE", "Test nhanh Dengue / sốt xuất huyết", f"dengue|sot xuat huyet|ns1; {RAPID}", "elisa|pcr", HC, 20, "tan_suat", "Test nhanh Dengue {muc_tieu}",
  note="Kháng nguyên (NS1) và kháng thể (IgG/IgM) là hai mặt hàng khác nhau; tên không nêu rõ thì không gán.")
A("TN-DENGUE", "muc_tieu", "Mục tiêu phát hiện", MUC_TIEU()); X("TN-SXH", "TN-DENGUE")
F("TN-COVID", "Test nhanh SARS-CoV-2", f"covid|sars-cov-2|sars cov 2; {RAPID}", "pcr|real time|realtime|elisa|tach chiet|cum a|influenza", HC, 20, "tan_suat", "Test nhanh SARS-CoV-2 {muc_tieu}")
A("TN-COVID", "muc_tieu", "Mục tiêu phát hiện", MUC_TIEU()); X("TN-COVID", "TN-COVID")
F("TN-CUM", "Test nhanh cúm A/B", f"cum a|influenza|cum a/b|flu a; {RAPID}", "elisa|pcr|covid|sars", HC, 20, "tan_suat", "Test nhanh cúm A/B {muc_tieu}")
A("TN-CUM", "muc_tieu", "Mục tiêu phát hiện", MUC_TIEU()); X("TN-CUM", "TN-CUM")
F("TN-MORP", "Test nhanh Morphin / ma túy", f"morphin|morphine|ma tuy|methamphetamin|thc|amphetamin; {RAPID}", "elisa|pcr|tiem|ong|vien", HC); X("TN-MORP", "TN-MORP")
F("NM", "Huyết thanh mẫu định nhóm máu", "", "", HC, 20, "tan_suat", "Huyết thanh mẫu định nhóm máu {khang_the}", note="Anti-A, Anti-B, Anti-D, Anti-AB")
A("NM", "khang_the", "Kháng thể", [("A", "Anti-A", "anti a|anti-a", ""), ("B", "Anti-B", "anti b|anti-b", ""), ("D", "Anti-D (Rh)", "anti d|anti-d", ""), ("AB", "Anti-AB", "anti ab|anti-ab", "")])
for k in ("A", "B", "D", "AB"):
    X(f"NM-{k}", "NM", k)
F("QT-DUONG", "Que thử đường huyết", "que thu duong huyet|que thu glucose|test duong huyet|strip duong huyet|que duong huyet", "may do", HC); X("QT-DUONG", "QT-DUONG")
F("QT-NT", "Que thử nước tiểu", "nuoc tieu; que thu|test thu|que|test", "", HC, 20, "tan_suat", "Que thử nước tiểu {so_thong_so} thông số")
A("QT-NT", "so_thong_so", "Số thông số", [("10", "10", "10 thong so|10 tham so|10 parameter", ""), ("11", "11", "11 thong so|11 tham so|11 parameter", "")])
X("QT-NT10", "QT-NT", "10"); X("QT-NT11", "QT-NT", "11")

# ---------------- Dung dịch ----------------
F("CON", "Cồn", "con", "iod|iot|sat khuan tay|gel|tuyet doi", N01, 20, "tan_suat", "Cồn {do} độ")
A("CON", "do", "Độ cồn", [("70", "70", "70 do|70°|70%|70o", ""), ("90", "90", "90 do|90°|90%|90o", "")]); X("DD-CON70", "CON", "70"); X("DD-CON90", "CON", "90")
F("NUOCCAT", "Nước cất", "nuoc cat", "tiem|truyen|pha tiem|rua|may", LAB, 20, "tan_suat", "Nước cất {so_lan} lần", note="1 lần và 2 lần là hai mặt hàng khác nhau; tên không nêu số lần thì không gán.")
A("NUOCCAT", "so_lan", "Số lần cất", [("1", "1", "1 lan|mot lan|cat 1 lan", "2 lan|hai lan"), ("2", "2", "2 lan|hai lan|cat 2 lan", "1 lan|mot lan")]); X("DD-NUOCCAT", "NUOCCAT", "2")
F("SATKHUAN-TAY", "Dung dịch sát khuẩn tay nhanh", "sat khuan tay", "phau thuat|rua tay|xa phong|giay|khan", N01); X("DD-SATKHUAN-TAY", "SATKHUAN-TAY")

# ---------------- Bơm kim tiêm ----------------
F("BT", "Bơm tiêm", "bom tiem", "insulin|cho an|nuoi|rua|kim luon|pha thuoc", N03, 20, "tan_suat", "Bơm tiêm {co}", note="Mỗi cỡ là một loại hàng; tên liệt kê nhiều cỡ không được gán.")
SZ = [("1", "1ml", "1ml|1cc"), ("3", "3ml", "3ml|3cc"), ("5", "5ml", "5ml|5cc"), ("10", "10ml", "10ml|10cc"), ("20", "20ml", "20ml|20cc"), ("50", "50ml", "50ml|50cc")]
A("BT", "co", "Cỡ", [(a, b, c, "") for a, b, c in SZ])
for a, b, c in SZ:
    X(f"BT-{a}", "BT", a)
F("BT-INSULIN", "Bơm tiêm insulin", "bom tiem; insulin", "", N03, 15); X("BT-INSULIN", "BT-INSULIN")
F("KIM-LAYTHUOC", "Kim lấy thuốc", "kim lay thuoc", "", N03); X("KIM-LAYTHUOC", "KIM-LAYTHUOC")
F("KIM-LUON", "Kim luồn tĩnh mạch", "kim luon", "", N03, 20, "tan_suat", "Kim luồn tĩnh mạch {co}", note="Mỗi cỡ G là một loại hàng; tên liệt kê nhiều cỡ hoặc cỡ chưa khai báo không được gán.")
A("KIM-LUON", "co", "Cỡ", [(f"{g}G", f"{g}G", f"{g}g|g{g}|{g} g|{g}gauge", "") for g in ("18", "20", "22", "24")])
for g in ("18", "20", "22", "24"):
    X(f"KIM-LUON-{g}G", "KIM-LUON", f"{g}G")
F("KIM-CHAMCUU", "Kim châm cứu", "kim cham cuu", "", DC); X("KIM-CHAMCUU", "KIM-CHAMCUU")
F("KIM-CHICHMAU", "Kim chích máu (lancet)", "kim chich mau|lancet|but chich mau", "", N03); X("KIM-CHICHMAU", "KIM-CHICHMAU"); X("KIM-CANHBUOM", "")

# ---------------- Găng tay, khẩu trang ----------------
F("GT", "Găng tay", "gang", "sieu am|cach dien", N07, 20, "vidu", "Găng tay {loai}")
A("GT", "loai", "Loại", [("PHAU_THUAT", "phẫu thuật tiệt trùng", "phau thuat|re:(?<!khong )tiet trung|vo trung|tiet khuan|vo khuan", "kham|khong tiet trung"),
                         ("KHAM", "khám không tiệt trùng", "kham|khong tiet trung|khong bot|cham soc", "phau thuat|re:(?<!khong )tiet trung|tiet khuan|vo trung|vo khuan|mo")])
X("GT-PT-TT", "GT", "PHAU_THUAT"); X(["GT-KHAM-HOP", "GT-KHAM-DOI"], "GT", "KHAM")
F("KT", "Khẩu trang", "khau trang", "", N07, 20, "vidu", "Khẩu trang {loai}")
A("KT", "loai", "Loại", [("Y_TE", "y tế", "y te|3 lop|4 lop|phau thuat", "n95|kn95|ffp2|than hoat tinh|vai|tre em"), ("N95", "N95", "n95|kn95|ffp2", "")])
X("KT-YTE", "KT", "Y_TE"); X("KT-N95", "KT", "N95")

# ---------------- Ống nghiệm, vật tư phòng xét nghiệm ----------------
F("ONG-NGHIEM", "Ống nghiệm lấy máu", "ong nghiem", "pcr", LAB, 20, "tan_suat", "Ống nghiệm lấy máu {chat}")
A("ONG-NGHIEM", "chat", "Chất chống đông / loại", [("HEPARIN", "heparin", "heparin", ""), ("EDTA", "EDTA", "edta", ""), ("CITRAT", "citrate", "citrat", ""), ("SERUM", "serum", "serum", "")])
for k in ("HEPARIN", "EDTA", "CITRAT", "SERUM"):
    X(f"ONG-{k}", "ONG-NGHIEM", k)
F("TIP-LOC", "Đầu típ có lọc tiệt trùng", "dau tip|dau col|tip|dau pipet; co loc|filter|loc", "khong loc", LAB, 20, "vidu", "Đầu típ {co} có lọc tiệt trùng")
A("TIP-LOC", "co", "Cỡ", [("10", "10µL", "10ul", ""), ("100", "100µL", "100ul", ""), ("200", "200µL", "200ul", ""), ("1000", "1000µL", "1000ul|1ml", "")])
for v in ("10", "100", "200", "1000"):
    X(f"TIP-{v}-LOC", "TIP-LOC", v)
F("PCR-ONG", "Ống PCR", "ong nghiem pcr|ong pcr|pcr tube", "", LAB, 20, "vidu", "Ống PCR {co}")
A("PCR-ONG", "co", "Cỡ", [("0.1", "0,1 ml", "0.1ml|0,1ml|0.1 ml|100ul", ""), ("0.2", "0,2 ml", "0.2ml|0,2ml|0.2 ml|200ul", "")]); X("PCR-ONG-01", "PCR-ONG", "0.1"); X("PCR-ONG-02", "PCR-ONG", "0.2")
F("ONG-LYTAM", "Ống ly tâm", "ong ly tam", "falcon|15ml|50ml|0.5ml|1.5ml|2ml|eppendorf", LAB, 20, "vidu"); X("LAB-ONGLYTAM", "ONG-LYTAM")
F("FALCON", "Ống falcon", "ong falcon|falcon tube|ong ly tam 15ml|ong ly tam 50ml", "", LAB, 20, "vidu"); X("LAB-FALCON", "FALCON")
F("GIA-FALCON", "Giá đựng ống falcon", "gia; falcon|ong ly tam", "", LAB, 15, "vidu", phu_kien=1, note="Bản thân là phụ kiện: được phép bắt đầu bằng 'giá đựng'"); X("LAB-GIA-FALCON", "GIA-FALCON")
F("HOP-LUUMAU", "Hộp lưu mẫu", "hop; luu mau|bao quan mau|cryo", "", LAB, 20, "vidu", phu_kien=1); X("LAB-HOP-LUUMAU", "HOP-LUUMAU")
F("LAM-KINH", "Lam kính", "lam kinh", "lamen|nham|mai", LAB); X("LAB-LAMKINH", "LAM-KINH")

# ---------------- Dây, ống thông, sonde ----------------
F("DAY-TRUYENDICH", "Dây truyền dịch", "day truyen dich", "may truyen|bom", N03); X("DAY-TRUYENDICH", "DAY-TRUYENDICH")
F("DAY-TRUYENMAU", "Dây truyền máu", "day truyen mau", "", N03); X("DAY-TRUYENMAU", "DAY-TRUYENMAU")
F("DAY-NOI-BTD", "Dây nối bơm tiêm điện", "day noi; bom tiem dien|bom tiem", "", N03, 20, "tan_suat", phu_kien=1, note="Bản thân là phụ kiện"); X("DAY-NOI-BTD", "DAY-NOI-BTD")
F("DAY-HUTNHOT", "Dây hút nhớt", "day hut nhot|ong hut nhot", "may", N03); X("DAY-HUTNHOT", "DAY-HUTNHOT")
F("DAY-THO-OXY", "Dây thở oxy", "day tho oxy|day oxy|canula", "mat na|mask", N05); X("DAY-THO-OXY", "DAY-THO-OXY")
F("MASK", "Mặt nạ", "mat na|mask", "", N05, 20, "tan_suat", "Mặt nạ {loai}")
A("MASK", "loai", "Loại", [("THO_OXY", "thở oxy", "oxy|tho", "khi dung|bong"), ("KHI_DUNG", "khí dung", "khi dung", "")]); X("MASK-OXY", "MASK", "THO_OXY"); X("MASK-KHIDUNG", "MASK", "KHI_DUNG")
F("ONG-THONG-DAHAY", "Ống thông dạ dày", "ong thong da day|sonde da day|ong cho an", "", N05); X("ONG-THONG-DAHAY", "ONG-THONG-DAHAY")
F("FOLEY", "Sonde Foley", "foley", "", N05, 20, "tan_suat", "Sonde Foley {so_nhanh} nhánh")
A("FOLEY", "so_nhanh", "Số nhánh", [("2", "2", "2 nhanh|2 way|hai nhanh", "3 nhanh"), ("3", "3", "3 nhanh|3 way|ba nhanh", "2 nhanh")]); X("SONDE-FOLEY2", "FOLEY", "2")
F("NELATON", "Sonde Nelaton", "nelaton", "", N05); X("SONDE-NELATON", "NELATON")
F("NOI-KHI-QUAN", "Ống nội khí quản", "ong noi khi quan|ong dat noi khi quan", "", N05); X("ONG-NOIKHIQUAN", "NOI-KHI-QUAN")

# ---------------- Bông băng gạc, giấy, gel ----------------
F("BONG", "Bông y tế thấm nước", "bong; tham nuoc|y te", "khong tham|tam|gac", N01); X("BONG-THAM", "BONG")
F("GAC-PT", "Gạc phẫu thuật", "gac; phau thuat", "bung|hut|lop", N01); X("GAC-PT", "GAC-PT")
F("BANG-CUON", "Băng cuộn", "bang cuon", "thun|keo|bot", N01); X("BANG-CUON", "BANG-CUON")
F("BANG-KEO", "Băng keo (lụa/giấy)", "bang keo; lua|giay", "chi thi|ca nhan|gac", N01); X("BANG-KEO", "BANG-KEO")
F("GEL-SIEUAM", "Gel siêu âm", "gel sieu am", "", MAY, 20, "tan_suat", note="Một loại hàng, nhiều đơn vị gốc (ml, can...): thống kê riêng từng đơn vị."); X("GEL-SIEUAM", "GEL-SIEUAM")
F("GIAY-SIEUAM", "Giấy in siêu âm", "giay in sieu am|giay sieu am", "", FILM); X("GIAY-SIEUAM", "GIAY-SIEUAM")
F("GIAY-DIENTIM", "Giấy điện tim", "giay dien tim", "", FILM, 20, "tan_suat", "Giấy điện tim {so_can} cần")
A("GIAY-DIENTIM", "so_can", "Số cần", [("3", "3", "3 can", "6 can"), ("6", "6", "6 can", "3 can")]); X("GIAY-DIENTIM3", "GIAY-DIENTIM", "3"); X("GIAY-DIENTIM6", "GIAY-DIENTIM", "6")
F("GIAY-IN-NHIET", "Giấy in nhiệt", "giay in nhiet", "dien tim|sieu am", FILM); X("GIAY-IN-NHIET", "GIAY-IN-NHIET")
F("PHIM-XQ", "Phim X-quang", "phim; x-quang|x quang|xquang", "bao ve|ao|tay", FILM); X("PHIM-XQ", "PHIM-XQ")
F("KEP-RON", "Kẹp rốn", "kep ron", "", DC); X("KEP-RON", "KEP-RON")
F("DE-LUOI", "Đè lưỡi gỗ", "de luoi", "", DC); X("DE-LUOI-GO", "DE-LUOI")

# ---------------- Thiết bị, đồ dùng bệnh viện ----------------
F("GIUONG-BN", "Giường bệnh nhân", "giuong; benh nhan|giuong benh", "tu dau giuong|tre em|nhi|sinh|mo|chan thuong|hoi suc|dien|vat ly", MAY, 20, "vidu"); X("TB-GIUONG-BN", "GIUONG-BN")
F("TU-DAUGIUONG", "Tủ đầu giường", "tu dau giuong", "giuong benh|giuong benh nhan", MAY, 20, "vidu"); X("TB-TU-DAUGIUONG", "TU-DAUGIUONG")
F("XE-TIEM", "Xe tiêm", "xe tiem|xe tiem thuoc", "", MAY, 20, "vidu"); X("TB-XE-TIEM", "XE-TIEM")
F("XE-DAY", "Xe đẩy bệnh nhân", "", "ca nhan|keo", MAY, 20, "vidu", "Xe đẩy bệnh nhân {tu_the}")
A("XE-DAY", "tu_the", "Tư thế", [("NAM", "nằm (băng ca)", "xe bang ca|bang ca khieng|bang ca benh nhan|bang ca cap cuu|xe day benh nhan nam|xe day nam", "xe lan|ngoi"),
                                  ("NGOI", "ngồi (xe lăn)", "xe lan|xe day benh nhan ngoi|xe day ngoi", "dien|nam|bang ca")])
X("TB-XE-DAY-NAM", "XE-DAY", "NAM"); X("TB-XE-DAY-NGOI", "XE-DAY", "NGOI")
F("TU-THUOC", "Tủ đựng thuốc", "tu dung thuoc|tu thuoc", "lanh|bao quan", MAY, 20, "vidu"); X("TB-TU-THUOC", "TU-THUOC")
F("DIEN-CHAM", "Máy điện châm", "may dien cham", "", MAY, 20, "vidu", phu_kien=1, note="Tên bắt đầu bằng 'máy': được phép (từ 'máy' nằm trong danh sách chặn của các họ vật tư)"); X("TB-DIEN-CHAM", "DIEN-CHAM")
F("KHI-ACETYLEN", "Bình khí acetylene", "acetylen|acetylence|axetylen", "", KHI, 20, "vidu"); X("KHI-ACETYLEN", "KHI-ACETYLEN")
F("BONGDEN-HAL", "Bóng đèn halogen 12V20W", "bong den; halogen; 12v20w|12v 20w|12v-20w|12v/20w", "", LK, 20, "vidu", phu_kien=1, note="Bản thân là phụ kiện"); X("LK-BONGDEN-HAL", "BONGDEN-HAL")
F("DAY-BOM-NHUDONG", "Dây bơm nhu động", "day bom nhu dong|ong bom nhu dong", "", LK, 20, "vidu", phu_kien=1, note="Bản thân là phụ kiện; tên không ghi máy nên giá có thể lẫn"); X("LK-DAY-BOM-NHUDONG", "DAY-BOM-NHUDONG")
F("ATCC", "Chủng chuẩn ATCC", "chung", "", LAB, 20, "vidu", "Chủng chuẩn {chung} ATCC")
A("ATCC", "chung", "Chủng vi sinh", [("ECOLI", "Escherichia coli", "escherichia coli|e. coli|e.coli", ""), ("SAUREUS", "Staphylococcus aureus", "staphylococcus aureus|s. aureus|s.aureus", ""),
                                       ("PSEUDO", "Pseudomonas aeruginosa", "pseudomonas|pseudomoas|aeruginosa", ""), ("EFAECALIS", "Enterococcus faecalis", "enterococcus faecalis|e. faecalis|e.faecalis", "")])
for k, ma in (("ECOLI", "ECOLI"), ("SAUREUS", "SAUREUS"), ("PSEUDO", "PSEUDO"), ("EFAECALIS", "EFAECALIS")):
    X(f"VS-ATCC-{ma}", "ATCC", k)

PHU_KIEN = [("nap", "Nắp ống, nắp chai: bộ phận, không phải ống/chai"), ("gia dung", "Giá đựng ..."), ("gia do", "Giá đỡ ..."), ("gia de", "Giá để ..."),
            ("hop dung", "Hộp đựng ..."), ("day noi", "Dây nối ..."), ("dau noi", "Đầu nối ..."), ("pin", "Pin cho máy ..."), ("bong den", "Bóng đèn ..."),
            ("linh kien", "Linh kiện ..."), ("phu kien", "Phụ kiện ..."), ("vat tu thay the", "Vật tư thay thế ..."), ("dung cho may", "Dùng cho máy ..."), ("bo phan", "Bộ phận ..."), ("may", "Máy ...: một cái máy không phải vật tư/thuốc thử nêu trong tên"), ("he thong", "Hệ thống ..."), ("thiet bi", "Thiết bị ...")]


def main():
    draft_rows = list(csv.DictReader(open(ROOT / "reports" / "loai_hang_v1" / "loai_hang_rules_draft.csv", encoding="utf-8-sig")))
    fam_group = {}
    for r in draft_rows:                       # nhóm hàng của họ = nhóm của luật nháp đầu tiên chuyển vào họ đó (giữ đúng bản nháp)
        new = dict(CROSS).get(r["ma_loai_hang"], "")
        if new:
            fam_group.setdefault(new.split(".")[0], r["nhom_hang"])
    for fam in FAM:
        fam["nhom_hang"] = fam_group.get(fam["ma_ho"], fam["nhom_hang"])
    cfg = ROOT / "config"
    ff = ["ma_ho", "ten_ho", "tu_bat_buoc", "tu_loai_tru", "nhom_hang", "uu_tien", "cho_phep_tu_dau_ten", "mau_ten", "nguon", "ghi_chu", "duyet"]
    af = ["ma_ho", "ma_truc", "ten_truc", "ma_gia_tri", "ten_gia_tri", "mau_nhan_dien", "mau_loai_tru", "mac_dinh", "ghi_chu"]
    for path, rows, fields in ((cfg / "loai_hang_rules.csv", FAM, ff), (cfg / "loai_hang_truc.csv", AX, af)):
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    with open(cfg / "loai_hang_phu_kien.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["tu_dau_ten", "ghi_chu"]); w.writerows(PHU_KIEN)
    draft_codes = {r["ma_loai_hang"] for r in draft_rows}
    CROSS[:] = [(o, n) for o, n in CROSS if o in draft_codes]            # chỉ giữ luật nháp thật sự tồn tại (16 luật ít giá trị đã bỏ ở bản nháp)
    with open(ROOT / "reports" / "loai_hang_v1" / "crosswalk_draft_to_new.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["ma_luat_nhap", "ma_loai_hang_moi"]); w.writerows(CROSS)
    draft = {r["ma_loai_hang"] for r in csv.DictReader(open(ROOT / "reports" / "loai_hang_v1" / "loai_hang_rules_draft.csv", encoding="utf-8-sig"))}
    missing = draft - {o for o, _ in CROSS}
    assert not missing, f"luật nháp chưa có trong crosswalk: {sorted(missing)}"
    print(len(FAM), "họ;", len({(r["ma_ho"], r["ma_truc"]) for r in AX}), "trục;", len(AX), "dòng giá trị;", len(CROSS), "dòng crosswalk")


if __name__ == "__main__":
    main()

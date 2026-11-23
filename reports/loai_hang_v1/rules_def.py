"""Nguồn soạn luật loại hàng (bản nháp v1) -> sinh config/loai_hang_rules_draft.csv. Cột `duyet` để trống cho chủ dự án.
Sửa luật ở ĐÂY rồi chạy lại (python reports/loai_hang_v1/rules_def.py); file CSV là bản sinh ra, engine.py đọc CSV.
Quy ước: uu_tien số nhỏ thắng (10 = rất cụ thể, 20 = thường, 40 = tên chung). nguon: vidu = có trong attach/vidu.xlsx; tan_suat = tên chung phổ biến trong dữ liệu identified.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIELDS = ["ma_loai_hang", "ten_loai_hang", "tu_bat_buoc", "tu_loai_tru", "don_vi_goc", "nhom_hang", "uu_tien", "nguon", "ghi_chu", "duyet"]
HC = "Hóa chất, sinh phẩm xét nghiệm"
LAB = "Vật tư phòng xét nghiệm"
DC = "Dụng cụ phẫu thuật, thủ thuật"
N02, N03, N04, N05, N06, N07 = "N02", "N03", "N04", "N05", "N06", "N07"
MAY = "Máy, thiết bị y tế"
FILM = "Phim, giấy in"
KHI = "Khí y tế"
LK = "Linh kiện, phụ kiện máy"
CHUAN = "hieu chuan;chat chuan;calib;control;kiem soat;chat kiem;noi kiem;ngoai kiem;qc;standard".replace(";", "|")
CHEMX = CHUAN + "|cal|chat chung|kem chat|kem theo|di kem|tien xu ly|pha loang|dung dich rua|ly giai|moi truong"
RULES = []


def R(ma, ten, req, exc="", unit="cái", nhom="", prio=20, nguon="tan_suat", note=""):
    RULES.append(dict(ma_loai_hang=ma, ten_loai_hang=ten, tu_bat_buoc=req, tu_loai_tru=exc, don_vi_goc=unit, nhom_hang=nhom, uu_tien=prio, nguon=nguon, ghi_chu=note, duyet=""))


# ---------------- Hóa chất sinh hóa: mỗi chất phân tích một loại hàng theo ml (+ biến thể theo test) ----------------
CHEM = [  # (mã, tên, tu_bat_buoc, loại trừ riêng, ưu tiên, nguồn, ghi chú)
    ("HDL", "HDL-Cholesterol", "hdl", "ldl", 10, "vidu", "Loại trừ LDL, chất chuẩn/kiểm"),
    ("LDL", "LDL-Cholesterol", "ldl", "hdl", 10, "vidu", "Loại trừ HDL, chất chuẩn/kiểm"),
    ("TRIG", "Triglycerides", "triglyceride|triglycerides|trigliceri|triglyceryd", "cholesterol", 10, "vidu", "Bộ kit gộp Cholesterol+Triglyceride bị loại"),
    ("CHOL", "Cholesterol toàn phần", "cholesterol", "hdl|ldl|non hdl|triglycerid|lipoprotein|apo", 20, "vidu", "Không lẫn HDL/LDL; không lẫn chất chuẩn"),
    ("GLU", "Glucose (huyết thanh)", "glucose", "%|truyen|tiem|que|strip|test nhanh|may do|dextrose|nacl|natri|hba1c|6 phosphate|g6pd|dung dich glucose|dung nap|tolerance", 20, "vidu", "Loại dịch truyền glucose, que thử đường huyết"),
    ("CREA", "Creatinine", "creatinin|creatinine", "cystatin|nuoc tieu|clearance|kinase|ck mb", 20, "vidu", "Jaffe hoặc enzym gộp chung"),
    ("UREA", "Urea (BUN)", "urea|bun", "uric|urease|nuoc tieu|%|agar|moi truong", 20, "vidu", ""),
    ("URIC", "Uric acid", "uric|acid uric", "", 20, "vidu", ""),
    ("AST", "AST (GOT)", "ast|got|asat|aspartate", "alt|gpt|alat", 20, "vidu", "Loại kit gộp AST/ALT"),
    ("ALT", "ALT (GPT)", "alt|gpt|alat|alanine", "ast|got|asat", 20, "vidu", "Loại kit gộp AST/ALT"),
    ("GGT", "GGT (Gamma GT)", "ggt|gama gt|gamma gt|g-gt|glutamyl|gama glutamyl", "", 20, "vidu", ""),
    ("AMY", "Amylase", "amylase", "lipase", 20, "vidu", ""),
    ("CK", "CK-NAC (Creatine kinase)", "ck-nac|ck nac|creatin kinase|creatine kinase|ck total", "mb", 20, "vidu", "CK-MB là loại hàng khác (chưa lập)"),
    ("ALB", "Albumin", "albumin", "%|truyen|tiem|micro|nieu|globulin|nguoi|human", 20, "tan_suat", ""),
    ("TP", "Protein toàn phần", "protein toan phan|total protein|protein tp", "nieu", 20, "tan_suat", ""),
    ("BILT", "Bilirubin toàn phần", "bilirubin toan phan|total bilirubin|bilirubin total|bilirubin tp|t-bil|tbil", "truc tiep|direct", 20, "tan_suat", ""),
    ("BILD", "Bilirubin trực tiếp", "bilirubin truc tiep|direct bilirubin|bilirubin direct|d-bil|dbil", "toan phan|total", 20, "tan_suat", ""),
    ("CA", "Calcium", "calcium|canxi", "%|clorid|clorua|chloride|gluconat|tiem|truyen|vien|sua|dong mau|khu", 20, "tan_suat", ""),
    ("CRP", "CRP", "crp", "test nhanh|que|hs crp|hs-crp", 20, "tan_suat", "CRP độ nhạy cao (hs-CRP) chưa tách"),
    ("HBA1C", "HbA1c", "hba1c|hemoglobin a1c|hemoglobin glycosyl", "may|dien cuc|cot", 20, "tan_suat", ""),
]
for ma, ten, req, exc, prio, nguon, note in CHEM:
    R(f"SH-{ma}-ML", f"{ten} (hóa chất, theo ml)", req, f"{exc}|{CHEMX}" if exc else CHEMX, "ml", HC, prio, nguon, note)
TEST_VARIANTS = ["HDL", "CHOL", "GLU", "CREA", "AST", "ALT"]
for ma, ten, req, exc, prio, nguon, note in CHEM:
    if ma in TEST_VARIANTS:
        R(f"SH-{ma}-TEST", f"{ten} (hóa chất, theo test)", req, f"{exc}|{CHEMX}" if exc else CHEMX, "test", HC, prio, "tan_suat", "Biến thể theo test của cùng chất phân tích")

R("SH-CAL-ML", "Chất hiệu chuẩn (calibrator) xét nghiệm, theo ml", "chat hieu chuan|chat chuan|calibrator|calib", "huyet hoc|may do|dien cuc|dau do|kenh|nhiet|kem chat|kem theo|di kem|bao gom", "ml", HC, 15, "vidu", "Không phải thuốc thử: giá tách riêng. Giá phụ thuộc chất phân tích (khoảng P25–P75 rộng): chỉ tham chiếu thô")
R("SH-CTL-ML", "Chất kiểm chuẩn / nội kiểm (control) xét nghiệm, theo ml", "control|chat kiem|noi kiem|chat chung|kiem soat chat luong", "huyet hoc|may do|dien cuc|dau do|kenh|nhiet|vi sinh|kem chat|kem theo|di kem|bao gom", "ml", HC, 15, "vidu", "Control N/P, QC 1/2; không phải thuốc thử. Giá phụ thuộc chất phân tích")
R("HH-CTL-ML", "Chất kiểm chuẩn huyết học (control), theo ml", "control|chat kiem|noi kiem|kiem soat chat luong; huyet hoc", "", "ml", HC, 12, "tan_suat", "Control máy huyết học (mức thấp/thường/cao)")

# ---------------- Huyết học ----------------
R("HH-PL-ML", "Dung dịch pha loãng máy huyết học, theo ml", "pha loang; huyet hoc", f"ly giai|rua|{CHUAN}", "ml", HC, 20, "vidu", "")
R("HH-LG-ML", "Dung dịch ly giải hồng cầu (đo HGB) máy huyết học, theo ml", "ly giai; huyet hoc|hong cau|hgb", f"pha loang|rua|{CHUAN}", "ml", HC, 20, "vidu", "")
R("HH-RUA-ML", "Dung dịch rửa máy huyết học, theo ml", "rua; huyet hoc", f"ly giai|pha loang|{CHUAN}", "ml", HC, 20, "vidu", "")

# ---------------- Sinh học phân tử ----------------
R("PCR-TC-TD", "Bộ tách chiết DNA/RNA tự động, theo test", "tach chiet; dna|rna|acid nucleic|axit nucleic|nucleic; tu dong|automated|automatic|magnetic|hat tu", "thu cong|manual", "test", HC, 20, "vidu", "")
R("PCR-TC-TC", "Bộ tách chiết DNA/RNA thủ công, theo test", "tach chiet; dna|rna|acid nucleic|axit nucleic|nucleic; thu cong|manual|cot ly tam|spin column", "tu dong|automated|automatic", "test", HC, 20, "vidu", "")
R("PCR-HBV-DNA", "Định lượng DNA virus viêm gan B (HBV DNA), theo test", "hbv|viem gan b; dna|pcr|real time|realtime", "test nhanh|hbsag|elisa|que|tach chiet|hbeag|hbeab|hbsab|hbcab", "test", HC, 20, "vidu", "")
R("PCR-HCV-RNA", "Định lượng RNA virus viêm gan C (HCV RNA), theo test", "hcv|viem gan c; rna|pcr|real time|realtime", "test nhanh|elisa|que|tach chiet|anti", "test", HC, 20, "tan_suat", "")

# ---------------- Test nhanh và nhóm máu ----------------
RAPID = [("HIV", "HIV", "hiv", "elisa|dinh luong|pcr|western"), ("HBSAG", "HBsAg (viêm gan B)", "hbsag", "elisa|dinh luong|pcr|hbeag|hbsab"),
         ("HCV", "Anti-HCV (viêm gan C)", "hcv", "elisa|dinh luong|pcr|rna|viem gan b"), ("GM", "Giang mai (Syphilis)", "giang mai|syphilis|tpha|rpr", "elisa|pcr"),
         ("SXH", "Sốt xuất huyết (Dengue NS1/IgG/IgM)", "dengue|sot xuat huyet|ns1", "elisa|pcr"),
         ("COVID", "SARS-CoV-2 kháng nguyên", "covid|sars-cov-2|sars cov 2", "pcr|real time|realtime|elisa|tach chiet"),
         ("CUM", "Cúm A/B", "cum a|influenza|cum a/b|flu a", "elisa|pcr"), ("MORP", "Morphin / ma túy", "morphin|morphine|ma tuy|methamphetamin|thc|amphetamin", "elisa|pcr|tiem|ong|vien")]
for ma, ten, req, exc in RAPID:
    R(f"TN-{ma}", f"Test nhanh {ten}", f"{req}; test nhanh|nhanh|rapid|que thu|cassette|khay thu", exc, "test", HC, 20, "tan_suat", "")
for ma, ten, req in [("A", "Anti-A", "anti a|anti-a"), ("B", "Anti-B", "anti b|anti-b"), ("D", "Anti-D (Rh)", "anti d|anti-d"), ("AB", "Anti-AB", "anti ab|anti-ab")]:
    R(f"NM-{ma}", f"Huyết thanh mẫu định nhóm máu {ten}", req, "", "lọ", HC, 20, "tan_suat", "Định nhóm máu")
R("QT-DUONG", "Que thử đường huyết, theo test", "que thu duong huyet|que thu glucose|test duong huyet|strip duong huyet|que duong huyet", "may do", "test", HC, 20, "tan_suat", "")
R("QT-NT10", "Que thử nước tiểu 10 thông số, theo test", "nuoc tieu; 10 thong so|10 tham so|10 parameter", "", "test", HC, 20, "tan_suat", "")
R("QT-NT11", "Que thử nước tiểu 11 thông số, theo test", "nuoc tieu; 11 thong so|11 tham so|11 parameter", "", "test", HC, 20, "tan_suat", "")

# ---------------- Dung dịch ----------------
R("DD-CON70", "Cồn 70 độ, theo ml", "con; 70 do|70°|70%|70 độ|70o", "iod|iot|sat khuan tay|gel|tuyet doi", "ml", "N01", 20, "tan_suat", "")
R("DD-CON90", "Cồn 90 độ, theo ml", "con; 90 do|90°|90%|90o", "iod|iot|sat khuan tay|gel|tuyet doi", "ml", "N01", 20, "tan_suat", "")
R("DD-NUOCCAT", "Nước cất (2 lần), theo ml", "nuoc cat", "tiem|truyen|pha tiem|rua|may", "ml", LAB, 20, "tan_suat", "")
R("DD-SATKHUAN-TAY", "Dung dịch sát khuẩn tay nhanh, theo ml", "sat khuan tay", "phau thuat|rua tay|xa phong|giay|khan", "ml", "N01", 20, "tan_suat", "")

# ---------------- Bơm kim tiêm ----------------
SYR = [("1", "1ml|1cc"), ("3", "3ml|3cc"), ("5", "5ml|5cc"), ("10", "10ml|10cc"), ("20", "20ml|20cc"), ("50", "50ml|50cc")]
for sz, alt in SYR:
    others = "|".join(a for z, a in SYR if z != sz)
    R(f"BT-{sz}", f"Bơm tiêm {sz}ml", f"bom tiem; {alt}", f"insulin|cho an|nuoi|rua|kim luon|pha thuoc|may|{others}", "cái", N03, 20, "tan_suat", "Mỗi cỡ là một loại hàng; tên liệt kê nhiều cỡ không được gán")
R("BT-INSULIN", "Bơm tiêm insulin 1ml", "bom tiem; insulin", "", "cái", N03, 15, "tan_suat", "")
R("KIM-LAYTHUOC", "Kim lấy thuốc", "kim lay thuoc", "", "cái", N03, 20, "tan_suat", "")
GAUGES = ("14", "16", "18", "20", "22", "24", "26")
for g in ("18", "20", "22", "24"):
    others = "|".join(f"{o}g|g{o}|{o} g|{o}gauge" for o in GAUGES if o != g)
    R(f"KIM-LUON-{g}G", f"Kim luồn tĩnh mạch {g}G", f"kim luon; {g}g|g{g}|{g} g|{g}gauge", others, "cái", N03, 20, "tan_suat", "Mỗi cỡ G là một loại hàng; tên liệt kê nhiều cỡ không được gán")
R("KIM-CHAMCUU", "Kim châm cứu", "kim cham cuu", "", "cái", DC, 20, "tan_suat", "Đơn vị gốc cái; hộp/vỉ không quy đổi nên chỉ liệt kê")
R("KIM-CHICHMAU", "Kim chích máu (lancet)", "kim chich mau|lancet|but chich mau", "", "cái", N03, 20, "tan_suat", "")

# ---------------- Găng tay, khẩu trang ----------------
R("GT-PT-TT", "Găng tay phẫu thuật tiệt trùng", "gang; phau thuat|tiet trung", "kham|khong tiet trung|sieu am|cach dien", "đôi", N07, 20, "tan_suat", "")
R("GT-KHAM-HOP", "Găng tay khám không tiệt trùng (theo hộp)", "gang; kham|khong tiet trung|khong bot", "phau thuat|re:(?<!khong )tiet trung|tiet khuan|vo trung|mo", "hộp", N07, 20, "vidu", "Đơn vị hộp: số lượng trong hộp thường không ghi nên chỉ so được nếu base_unit là hộp")
R("GT-KHAM-DOI", "Găng tay khám không tiệt trùng (theo đôi)", "gang; kham|khong tiet trung|khong bot", "phau thuat|re:(?<!khong )tiet trung|tiet khuan|vo trung|mo", "đôi", N07, 20, "vidu", "")
R("KT-YTE", "Khẩu trang y tế", "khau trang; y te|3 lop|4 lop|phau thuat", "n95|than hoat tinh|vai|tre em", "cái", N07, 20, "tan_suat", "")
R("KT-N95", "Khẩu trang N95", "khau trang; n95|kn95|ffp2", "", "cái", N07, 20, "vidu", "")

# ---------------- Ống nghiệm, vật tư phòng xét nghiệm ----------------
for ma, ten, req in [("HEPARIN", "heparin", "heparin"), ("EDTA", "EDTA", "edta"), ("CITRAT", "citrate", "citrat"), ("SERUM", "serum (không chất chống đông)", "serum")]:
    R(f"ONG-{ma}", f"Ống nghiệm lấy máu {ten}", f"ong nghiem; {req}", "chimigly" if ma != "SERUM" else "", "ống", LAB, 20, "tan_suat", "")
for v, alt in [("10", "10ul|10 ul|10 µl"), ("100", "100ul"), ("200", "200ul"), ("1000", "1000ul|1ml")]:
    R(f"TIP-{v}-LOC", f"Đầu típ {v}µL có lọc tiệt trùng", f"dau tip|dau col|tip|dau pipet; {alt}; co loc|filter|loc", "khong loc", "hộp", LAB, 20, "vidu", "Mỗi cỡ là một loại hàng; hộp = hộp nguyên (cỡ hộp 96/1000 chiếc khác nhau chưa tách)")
R("PCR-ONG-01", "Ống PCR 0,1 ml", "ong nghiem pcr|ong pcr|pcr tube; 0.1ml|0,1ml|0.1 ml|100ul", "", "hộp", LAB, 20, "vidu", "")
R("PCR-ONG-02", "Ống PCR 0,2 ml", "ong nghiem pcr|ong pcr|pcr tube; 0.2ml|0,2ml|0.2 ml|200ul", "", "hộp", LAB, 20, "vidu", "")
R("LAB-ONGLYTAM", "Ống ly tâm", "ong ly tam", "falcon|15ml|50ml|0.5ml|1.5ml|2ml|eppendorf", "cái", LAB, 20, "vidu", "Cỡ chưa tách")
R("LAB-FALCON", "Ống falcon", "ong falcon|falcon tube|ong ly tam 15ml|ong ly tam 50ml", "gia|rack", "cái", LAB, 20, "vidu", "")
R("LAB-GIA-FALCON", "Giá đựng ống falcon", "gia; falcon|ong ly tam", "", "cái", LAB, 15, "vidu", "")
R("LAB-HOP-LUUMAU", "Hộp lưu mẫu", "hop; luu mau|bao quan mau|cryo", "", "cái", LAB, 20, "vidu", "")
R("LAB-LAMKINH", "Lam kính", "lam kinh", "lamen|nham|mai", "hộp", LAB, 20, "tan_suat", "")

# ---------------- Dây, ống thông, sonde ----------------
R("DAY-TRUYENDICH", "Dây truyền dịch", "day truyen dich", "may truyen|bom", "bộ", N03, 20, "tan_suat", "")
R("DAY-TRUYENMAU", "Dây truyền máu", "day truyen mau", "", "bộ", N03, 20, "tan_suat", "")
R("DAY-NOI-BTD", "Dây nối bơm tiêm điện", "day noi; bom tiem dien|bom tiem", "", "cái", N03, 20, "tan_suat", "")
R("DAY-HUTNHOT", "Dây hút nhớt", "day hut nhot|ong hut nhot", "may", "cái", N03, 20, "tan_suat", "Cỡ (số) chưa tách")
R("DAY-THO-OXY", "Dây thở oxy", "day tho oxy|day oxy|canula", "mat na|mask", "cái", N05, 20, "tan_suat", "1 nhánh / 2 nhánh chưa tách")
R("MASK-OXY", "Mặt nạ thở oxy", "mat na; oxy|tho", "khi dung|bong", "cái", N05, 20, "tan_suat", "")
R("MASK-KHIDUNG", "Mặt nạ khí dung", "mat na|mask; khi dung", "", "cái", N05, 20, "tan_suat", "")
R("ONG-THONG-DAHAY", "Ống thông dạ dày", "ong thong da day|sonde da day|ong cho an", "", "cái", N05, 20, "tan_suat", "Cỡ (Fr) chưa tách")
R("SONDE-FOLEY2", "Sonde Foley 2 nhánh", "foley; 2 nhanh", "3 nhanh", "cái", N05, 20, "tan_suat", "")
R("SONDE-NELATON", "Sonde Nelaton", "nelaton", "", "cái", N05, 20, "tan_suat", "")
R("ONG-NOIKHIQUAN", "Ống nội khí quản", "ong noi khi quan|ong dat noi khi quan", "", "cái", N05, 20, "tan_suat", "Có/không bóng chèn chưa tách")

# ---------------- Bông băng gạc, giấy, gel ----------------
R("BONG-THAM", "Bông y tế thấm nước", "bong; tham nuoc|y te", "khong tham|tam|gac", "g", "N01", 20, "tan_suat", "Theo g (đã quy đổi kg → g)")
R("GAC-PT", "Gạc phẫu thuật", "gac; phau thuat", "bung|hut|lop", "miếng", "N01", 20, "tan_suat", "Gạc ổ bụng tách riêng chưa lập")
R("BANG-CUON", "Băng cuộn", "bang cuon", "thun|keo|bot", "cuộn", "N01", 20, "tan_suat", "Cỡ chưa tách")
R("BANG-KEO", "Băng keo (lụa/giấy)", "bang keo; lua|giay", "chi thi|ca nhan|gac", "cuộn", "N01", 20, "tan_suat", "")
R("GEL-SIEUAM", "Gel siêu âm", "gel sieu am", "", "ml", MAY, 20, "tan_suat", "Chỉ đơn vị ml; can/chai/tuýp không cùng thể tích nên chỉ liệt kê")
R("GIAY-SIEUAM", "Giấy in siêu âm", "giay in sieu am|giay sieu am", "", "cuộn", FILM, 20, "tan_suat", "")
R("GIAY-DIENTIM3", "Giấy điện tim 3 cần", "giay dien tim; 3 can", "", "cuộn", FILM, 20, "tan_suat", "")
R("GIAY-DIENTIM6", "Giấy điện tim 6 cần", "giay dien tim; 6 can", "", "tập", FILM, 20, "tan_suat", "")
R("GIAY-IN-NHIET", "Giấy in nhiệt", "giay in nhiet", "dien tim|sieu am", "cuộn", FILM, 20, "tan_suat", "")
R("PHIM-XQ", "Phim X-quang", "phim; x-quang|x quang|xquang", "bao ve|ao|tay", "tờ", FILM, 20, "tan_suat", "Cỡ phim chưa tách")

# ---------------- Dụng cụ nhỏ ----------------
R("KEP-RON", "Kẹp rốn", "kep ron", "", "cái", DC, 20, "tan_suat", "")
R("DE-LUOI-GO", "Đè lưỡi gỗ", "de luoi", "", "cái", DC, 20, "tan_suat", "")

# ---------------- Thiết bị, đồ dùng bệnh viện (ít, theo vidu) ----------------
R("TB-GIUONG-BN", "Giường bệnh nhân", "giuong; benh nhan|giuong benh", "tu dau giuong|tre em|nhi|sinh|mo|chan thuong|hoi suc|dien|vat ly", "cái", MAY, 20, "vidu", "Giường cơ bản; giường điện, giường hồi sức không gộp")
R("TB-TU-DAUGIUONG", "Tủ đầu giường", "tu dau giuong", "giuong benh|giuong benh nhan", "cái", MAY, 20, "vidu", "")
R("TB-XE-TIEM", "Xe tiêm", "xe tiem|xe tiem thuoc", "", "cái", MAY, 20, "vidu", "")
R("TB-XE-DAY-NAM", "Xe đẩy bệnh nhân nằm (băng ca)", "xe bang ca|bang ca khieng|bang ca benh nhan|bang ca cap cuu|xe day benh nhan nam|xe day nam", "ca nhan|keo", "cái", MAY, 20, "vidu", "")
R("TB-XE-DAY-NGOI", "Xe đẩy bệnh nhân ngồi (xe lăn)", "xe lan|xe day benh nhan ngoi|xe day ngoi", "dien", "cái", MAY, 20, "vidu", "")
R("TB-TU-THUOC", "Tủ đựng thuốc", "tu dung thuoc|tu thuoc", "lanh|bao quan", "cái", MAY, 20, "vidu", "")
R("TB-DIEN-CHAM", "Máy điện châm", "may dien cham", "", "cái|máy", MAY, 20, "vidu", "")
R("KHI-ACETYLEN", "Bình khí acetylene", "acetylen|acetylence|axetylen", "", "bình", KHI, 20, "vidu", "")
R("LK-BONGDEN-HAL", "Bóng đèn halogen 12V20W", "bong den; halogen; 12v20w|12v 20w|12v-20w|12v/20w", "", "cái", LK, 20, "vidu", "")
R("LK-DAY-BOM-NHUDONG", "Dây bơm nhu động", "day bom nhu dong|ong bom nhu dong", "", "cái", LK, 20, "vidu", "Hợp theo máy: tên không ghi máy nên giá có thể lẫn")
for ma, ten, req in [("ECOLI", "Escherichia coli ATCC", "escherichia coli|e. coli|e.coli"), ("SAUREUS", "Staphylococcus aureus ATCC", "staphylococcus aureus|s. aureus|s.aureus"),
                     ("PSEUDO", "Pseudomonas aeruginosa ATCC", "pseudomonas|pseudomoas|aeruginosa"), ("EFAECALIS", "Enterococcus faecalis ATCC", "enterococcus faecalis|e. faecalis|e.faecalis")]:
    R(f"VS-ATCC-{ma}", f"Chủng chuẩn {ten}", f"chung; {req}", "", "bộ", LAB, 20, "vidu", "Chủng vi sinh chuẩn ATCC")


def main():
    out = ROOT / "reports" / "loai_hang_v1" / "loai_hang_rules_draft.csv"
    seen = set()
    rules = [r for r in RULES if r]
    for r in rules:
        assert r["ma_loai_hang"] not in seen, r["ma_loai_hang"]; seen.add(r["ma_loai_hang"])
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rules)
    print(len(rules), "luật ->", out)


if __name__ == "__main__":
    main()

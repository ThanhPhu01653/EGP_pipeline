"""M8 (chỉ đọc): mỗi từ điển (tu_dien) đã có bộ sinh ứng viên chưa? Với từ điển chưa có, dựng thử hàng chờ bằng quét giá trị chưa khớp theo tần suất (đo kích thước thật trên Silver run mốc).
Định dạng hàng chờ đề xuất: loai, gia_tri, so_dong, so_gia_tri_lien_quan, vi_du, de_xuat, trang_thai, nguoi_duyet, ngay (ghi vào config/queue/<loai>.csv sau khi duyệt sang config chính).
Ghi: M8_queue_sizes.csv, M8_queue_samples.csv."""
import json
import re
from collections import Counter

from audit_common import *

con = connect()
cfg = read_json(ROOT / "config" / "identity_rules.json")
summary, samples = [], []


def add(loai, generator, n_values, n_rows, examples, note):
    summary.append((loai, generator, n_values, n_rows, " | ".join(str(e) for e in examples[:5])[:200], note))


# đơn vị: giá trị chưa khớp
rows = con.execute("select unit, unit_status, count(*) from s where unit is not null and unit_status in ('unmapped','needs_review','invalid') group by 1,2 order by 3 desc").fetchall()
add("don_vi", "khong_co (chi co auto_correct fuzzy luc chay; khong xuat hang cho)", len(rows), sum(r[2] for r in rows), [f"{r[0]}({r[2]})" for r in rows[:5]], "unit_status in unmapped/needs_review/invalid")
for r in rows[:30]:
    samples.append(("don_vi", r[0], r[2], r[1]))
# xuất xứ: needs_review / unmapped / multiple_candidates; hàng chờ khả thi = các giá trị lặp >= 20 dòng
allq = con.execute("select origin_raw, origin_status, count(*) c from s where origin_status in ('needs_review','unmapped','multiple_candidates') and origin_raw is not null group by 1,2").fetchall()
head = sorted((r for r in allq if r[2] >= 20), key=lambda r: -r[2])
add("xuat_xu", "khong_co (Silver ghi origin_status nhung khong co hang cho tong hop)", len(head), sum(r[2] for r in head), [f"{str(r[0])[:30]}({r[2]})" for r in head[:5]],
    f"đầu hàng: giá trị >= 20 dòng; toàn bộ chưa giải quyết = {len(allq):,} giá trị / {sum(r[2] for r in allq):,} dòng (đuôi dài văn bản tự do)")
for r in head[:30]:
    samples.append(("xuat_xu", str(r[0])[:80], r[2], r[1]))
# placeholder model: giá trị model ngắn, lặp nhiều, không phải mã
rows = con.execute("""select lower(trim(model)), count(*) from s where model_status='present' and model is not null
                      group by 1 having count(*) >= 50 and length(lower(trim(model))) <= 12 and not regexp_matches(lower(trim(model)), '[0-9]') order by 2 desc""").fetchall()
add("placeholder_model", "khong_co", len(rows), sum(r[1] for r in rows), [f"{r[0]}({r[1]})" for r in rows[:5]], "giá trị model status=present, >=50 dòng, <=12 ký tự, không chứa chữ số (ứng viên placeholder)")
for r in rows[:30]:
    samples.append(("placeholder_model", r[0], r[1], ""))
# cụm tham chiếu: giá trị hãng dài, lặp, chưa bị gắn needs_review
rows = con.execute("""select lower(trim(manufacturer)), count(*) from s where manufacturer is not null and manufacturer_status <> 'needs_review'
                      group by 1 having count(*) >= 20 and array_length(string_split(lower(trim(manufacturer)), ' ')) >= 6
                      and not regexp_matches(lower(trim(manufacturer)), 'công ty|cổ phần|tnhh|ltd|limited|gmbh|corp|inc|co\\.|jsc') order by 2 desc""").fetchall()
add("cum_tham_chieu", "khong_co (cum duoc them tay, vd 'mua tai' bi bo vi bat nham)", len(rows), sum(r[1] for r in rows), [f"{r[0][:40]}({r[1]})" for r in rows[:5]], "giá trị hãng >= 6 từ, >= 20 dòng, chưa needs_review")
for r in rows[:30]:
    samples.append(("cum_tham_chieu", r[0][:100], r[1], ""))
# token pháp nhân: token cuối của key (accepted) chưa nằm trong danh sách, xuất hiện ở nhiều key
keys = [r[0] for r in con.execute("select distinct manufacturer_key from s where manufacturer_status='accepted' and manufacturer_key is not null").fetchall()]
legal = set(cfg["legal_entity_tokens_latin_suffix"]) | {t for x in cfg["legal_entity_tokens_vn_both_ends"] for t in x.split()}
last = Counter(k.split()[-1] for k in keys if len(k.split()) >= 2)
cand = [(t, n) for t, n in last.most_common() if t not in legal and n >= 15 and len(t) <= 8]
add("token_phap_nhan", "khong_co", len(cand), sum(n for _, n in cand), [f"{t}({n})" for t, n in cand[:8]], "token cuối của key accepted, >= 15 key, chưa là token pháp nhân (có cả từ ngành như 'medical', 'vina')")
for t, n in cand[:30]:
    samples.append(("token_phap_nhan", t, n, ""))
# địa danh, alias hãng đã có
add("dia_danh", "reports/silver_rerun_prep/dia_danh_ung_vien.py -> dia_danh_ung_vien.csv", 175, "", ["abbott", "sysmex", "biomerieux"], "đã có; tiêu chí = key một từ là từ đầu của >= 5 key khác; phần lớn là tên hãng thật, chưa có nhãn người")
add("alias_hang", "reports/identity_profile/run_identity_profile.py -> alias_candidates.csv (fuzzy) + simulate v3/v4b -> merge_review_*.csv", "", "", [], "đã có; nhãn người trong alias_candidates_reviewed_v1.csv (228 cặp) và merge_review_v3.csv (363 cụm)")
write_csv("M8_queue_sizes.csv", ["tu_dien", "bo_sinh_ung_vien", "so_gia_tri_hang_cho_uoc_tinh", "so_dong", "vi_du", "ghi_chu"], summary)
write_csv("M8_queue_samples.csv", ["loai", "gia_tri", "so_dong", "ghi_chu"], samples)
for s_ in summary:
    print(s_[:4], s_[4][:100])

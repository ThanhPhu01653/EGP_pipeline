"""Pha 2, mục 6: ba luật CHỈ ĐO, KHÔNG ÁP (task_2411_rules_phase2.md). Ghi reports/rules_phase2/de_xuat_model.csv: mỗi luật 1 dòng TONG (số giá trị, số dòng, số dòng identified)
và 20 dòng MAU ngẫu nhiên (seed cố định). Không sửa config/code. Chạy trên Silver run mốc.
  R1  model trùng hoặc chứa tên hãng ("greetmed", "reckondiagnosticspvtltd"): so sánh dạng đã bỏ ký tự không phải chữ/số (squash) của model_match_key với key hãng
      (a) trung_ca_key: model = cả key hãng; (b) trung_mot_token: model = một token >= 5 ký tự của key hãng; (c) chua_key: model chứa cả key hãng (>= 6 ký tự) nhưng không bằng.
  R2  model chỉ là quy cách ("100t", "50 test"): số tối đa 4 chữ số (không đầu 0; 5-6 chữ số như "222605l" là mã) + đơn vị đóng gói/thể tích (t, test, ml, ul, l, g, mg, kg, hộp, chai, lọ...), có thể "NxM".
  R3  key hãng chứa "tkhq số <số>" (số tờ khai hải quan): regex tkhq (số)? \\d+ trên manufacturer_key.
"""
import random
import re

from common import *

con = connect()
random.seed(20261124)
rows_db = con.execute("""select manufacturer_key, model_match_key, count(*) n, count(*) filter (where identity_tier = 'identified') ni
                         from s where manufacturer_key is not null and model_match_key is not null and model_status = 'present' group by 1, 2""").fetchall()
total_rows = con.execute("select count(*) from s").fetchone()[0]
squash = lambda t: re.sub(r"[^0-9a-zà-ỹđ]", "", t)  # noqa: E731
UNITS = r"(?:t|test|tests|rxn|rxns|ml|μl|ul|l|lít|g|gr|mg|kg|ng|cái|chiếc|hộp|bộ|chai|lọ|ống|viên|tấm|que|kit|túi|gói)"
R2 = re.compile(rf"^\s*[1-9]\d{{0,3}}(?:[.,]\d+)?(?:\s*[x×*]\s*[1-9]\d{{0,3}}(?:[.,]\d+)?)?\s*{UNITS}(?:\s*[/x×]\s*\d+(?:[.,]\d+)?\s*{UNITS}?)?\s*$")
R3 = re.compile(r"tkhq\s*(?:số|so)?\s*\d+")

hits = {"R1a_trung_ca_key": [], "R1b_trung_mot_token_cua_key": [], "R1c_chua_ca_key": [], "R2_model_chi_la_quy_cach": [], "R3_key_hang_chua_tkhq": []}
for key, model, n, ni in rows_db:
    sk, sm = squash(key), squash(model)
    if sm and len(sk) >= 5:
        if sm == sk:
            hits["R1a_trung_ca_key"].append((key, model, n, ni))
        elif any(len(t) >= 5 and squash(t) == sm for t in key.split()):
            hits["R1b_trung_mot_token_cua_key"].append((key, model, n, ni))
        elif len(sk) >= 6 and sk in sm:
            hits["R1c_chua_ca_key"].append((key, model, n, ni))
    if R2.match(model):
        hits["R2_model_chi_la_quy_cach"].append((key, model, n, ni))
r3 = [(k, n, ni) for k, n, ni in con.execute("select manufacturer_key, count(*), count(*) filter (where identity_tier = 'identified') from s where manufacturer_key is not null group by 1").fetchall() if R3.search(k)]
out, summary = [], []
for name, lst in hits.items():
    if name.startswith("R3"):
        vals, nrows, nid = len(r3), sum(x[1] for x in r3), sum(x[2] for x in r3)
        pool = [(k, "", n, ni) for k, n, ni in r3]
    else:
        vals, nrows, nid = len(lst), sum(x[2] for x in lst), sum(x[3] for x in lst)
        pool = lst
    summary.append((name, vals, nrows, nid))
    out.append(("TONG", name, "", "", vals, nrows, nid, f"{100 * nrows / total_rows:.3f}% tổng dòng Silver; {min(20, len(pool))} dòng MAU bên dưới là ngẫu nhiên (seed 20261124)"))
    for key, model, n, ni in random.sample(pool, min(20, len(pool))):
        out.append(("MAU", name, key, model, "", n, ni, ""))
write_csv("de_xuat_model.csv", ["loai_dong", "luat", "key_hang", "model_match_key", "so_gia_tri", "so_dong", "so_dong_identified", "ghi_chu"], out)
for s_ in summary:
    print(s_)

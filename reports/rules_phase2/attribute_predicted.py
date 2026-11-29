"""Quy khác biệt về từng mục pha 2 TRƯỚC khi chạy Silver (dự báo) và kiểm tái tạo baseline.
(1) Tắt MỌI mục pha 2 -> key hãng/trạng thái hãng/trạng thái model của mọi giá trị phải trùng 100% với Silver run mốc (chỉ khác 2 alias bị đổi đích do mục 3a: xem alias_redirects.csv).
(2) Bộ luật đầy đủ -> mọi giá trị khác baseline phải quy được về >= 1 mục (bật RIÊNG mục đó đã đổi kết quả). Giá trị khác mà không mục nào riêng lẻ giải thích = tương tác/không quy được -> báo.
Ghi: attribution_predicted.csv (mỗi giá trị đổi: cột, giá trị, key cũ/mới, mục, số dòng) và attribution_predicted.json.
Mục: item2 (lỗi gõ pháp nhân), item3a (alias viết tắt M5), item3b (token SE/SAE), item4 (mua tại), item6a (chi tiết theo/theo biểu), item6b (alias erba)."""
import json
from collections import Counter, defaultdict

from common import *
from equipment_normalization import identity
from variants import ITEMS, variant

con = connect()
mans = {m: (k, st, n, ni) for m, k, st, n, ni in con.execute("""select manufacturer, any_value(manufacturer_key), any_value(manufacturer_status), count(*), count(*) filter (where identity_tier='identified')
                                                              from s where manufacturer is not null group by 1""").fetchall()}
models = {m: (st, n, ni) for m, st, n, ni in con.execute("""select model, any_value(model_status), count(*), count(*) filter (where identity_tier='identified') from s where model is not null group by 1""").fetchall()}


def mfr_result(off):
    out = {}
    with variant(off):
        for m in mans:
            d = identity.manufacturer_key(m)
            out[m] = (d["manufacturer_key"], d["manufacturer_status"])
    return out


def model_result(off):
    out = {}
    with variant(off):
        for m in models:
            out[m] = identity.model_status(m)["model_status"]
    return out


base_m = {m: (v[0], v[1]) for m, v in mans.items()}
base_s = {m: v[0] for m, v in models.items()}
all_off = mfr_result(ITEMS)
diff0 = [m for m in mans if all_off[m] != base_m[m]]
print("(1) tái tạo baseline khi tắt mọi mục pha 2: giá trị hãng khác Silver:", len(diff0), "/", len(mans), "| dòng:", sum(mans[m][2] for m in diff0))
for m in diff0[:6]:
    print("    ", m[:70], base_m[m], "->", all_off[m])
all_off_model = model_result(ITEMS)
diff0m = [m for m in models if all_off_model[m] != base_s[m]]
print("    model khác Silver:", len(diff0m), "/", len(models))
full = mfr_result(())
only = {i: mfr_result(tuple(x for x in ITEMS if x != i)) for i in ITEMS}
full_model = model_result(())
only_model = {i: model_result(tuple(x for x in ITEMS if x != i)) for i in ("item4_mua_tai", "item6a_cum_tham_chieu")}

rows, per_item, unattr = [], defaultdict(lambda: [0, 0, 0]), []
for m in mans:
    if full[m] == base_m[m]:
        continue
    items = tuple(i for i in ITEMS if only[i][m] != base_m[m])
    n, ni = mans[m][2], mans[m][3]
    if not items:
        unattr.append(m)
        items = ("KHONG_QUY_DUOC",)
    label = "+".join(i.split("_")[0] for i in items)
    b = per_item[label]
    b[0] += 1
    b[1] += n
    b[2] += ni
    rows.append(("hang", m[:150].replace("\n", " "), base_m[m][0], base_m[m][1], full[m][0], full[m][1], label, n, ni))
for m in models:
    if full_model[m] == base_s[m]:
        continue
    items = tuple(i for i in only_model if only_model[i][m] != base_s[m])
    label = "+".join(i.split("_")[0] for i in items) or "KHONG_QUY_DUOC"
    n, ni = models[m][1], models[m][2]
    b = per_item["model:" + label]
    b[0] += 1
    b[1] += n
    b[2] += ni
    rows.append(("model", m[:150].replace("\n", " "), "", base_s[m], "", full_model[m], label, n, ni))
write_csv("attribution_predicted.csv", ["cot", "gia_tri", "key_cu", "trang_thai_cu", "key_moi", "trang_thai_moi", "muc", "so_dong", "so_dong_identified"], rows)
res = {"tai_tao_baseline_tat_moi_muc": {"gia_tri_hang_khac": len(diff0), "gia_tri_model_khac": len(diff0m), "vi_du": [(m[:60], base_m[m], all_off[m]) for m in diff0[:5]]},
       "du_bao_theo_muc": {k: {"so_gia_tri": v[0], "so_dong": v[1], "so_dong_identified": v[2]} for k, v in sorted(per_item.items())},
       "khong_quy_duoc": unattr[:20]}
json.dump(res, open(OUT / "attribution_predicted.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res["du_bao_theo_muc"], ensure_ascii=False, indent=1))
print("không quy được:", len(unattr))

"""M2 (chỉ đọc): so khớp hãng trên PHẦN TÊN RIÊNG. Token chung = token xuất hiện ở >= N manufacturer_key phân biệt trong Silver run mốc (đo theo tần suất,
không dùng danh sách tay). Độ giống = rapidfuzz.fuzz.ratio trên chuỗi còn lại sau khi bỏ token chung. Đo trên 228 cặp trong alias_candidates_reviewed_v1.csv:
nhãn thật = quyết định cuối của chủ dự án: 161 cạnh gộp, 21 cặp không gộp (16 nhãn + 5 ghi đè); 46 cặp đã được luật chung gộp sẵn nằm ngoài ma trận. Ghi: M2_confusion.csv, M2_pairs.csv (N được chọn), M2_result.json.
Lưu ý: nhãn này là nhãn của chủ dự án (không phải của trợ lý AI); 228 cặp là các cặp fuzzy >= 90% nên không có cặp 'dễ' (giống thấp)."""
import csv
import json
from collections import Counter

from rapidfuzz import fuzz

from audit_common import *

con = connect()
keys = [r[0] for r in con.execute("select distinct manufacturer_key from s where manufacturer_key is not null").fetchall()]
freq = Counter()
for k in keys:
    for t in set(k.split()):
        freq[t] += 1
IP = ROOT / "reports" / "identity_profile"
rows_all = list(csv.DictReader(open(IP / "alias_candidates_reviewed_v1.csv", encoding="utf-8-sig")))
status = {r["rank"]: r["status"] for r in csv.DictReader(open(IP / "alias_pairs_resolved.csv", encoding="utf-8-sig"))}
# 228 cặp = 161 cạnh gộp + 21 không gộp + 46 cặp đã được gộp sẵn bởi luật chung (không cần alias): 46 cặp này không vào ma trận, chỉ báo riêng
rows = [r for r in rows_all if status[r["rank"]] in ("cạnh", "không gộp", "không gộp (f/ghi đè)")]
already = [r for r in rows_all if status[r["rank"]] == "đã gộp bởi quy tắc"]
NO_MERGE = {73, 78, 128, 211, 89}
FORCE_MERGE = {79}


def truth(r):
    return status[r["rank"]] == "cạnh"


def proper(key, n):
    toks = [t for t in key.split() if freq.get(t, 0) < n]
    return " ".join(toks)


labels = Counter(("gop" if truth(r) else "khong_gop") for r in rows)
raw_labels = Counter(r["accepted"].strip().lower() for r in rows)
print("nhãn:", labels, "| nhãn gốc:", raw_labels.most_common(8))
base_sims = [float(r["similarity_pct"]) for r in rows]
out = []
detail = {}
for n in (2, 3, 5, 10, 20, 50, 100, 200, 500):
    for thr in (85.0, 90.0):
        tp = fn = fp = tn = 0
        det = []
        for r in rows:
            a, b = proper(r["key_a"], n), proper(r["key_b"], n)
            if not a or not b:                       # không còn tên riêng: giữ quyết định theo độ giống toàn khóa
                sim = float(r["similarity_pct"])
                mode = "khong_con_ten_rieng"
            else:
                sim = fuzz.ratio(a, b)
                mode = "ten_rieng"
            pred = sim >= thr
            t = truth(r)
            tp += pred and t
            fn += (not pred) and t
            fp += pred and (not t)
            tn += (not pred) and (not t)
            det.append((r["rank"], r["key_a"], r["key_b"], t, round(sim, 1), pred, mode, a, b))
        out.append((n, thr, tp, fn, fp, tn, tp + fn, fp + tn, round(tp / max(tp + fn, 1), 4), round(tn / max(fp + tn, 1), 4)))
        detail[(n, thr)] = det
header = ["N_token_chung", "nguong_giong", "TP_giu_gop_dung", "FN_mat_canh_gop", "FP_gop_nham_con_lai", "TN_tu_loai_cap_khong_gop", "so_cap_gop", "so_cap_khong_gop",
          "recall_giu_canh_gop", "ti_le_tu_loai_cap_khong_gop"]
write_csv("M2_confusion.csv", header, out)
# chọn (N, ngưỡng) có đồng thuận với nhãn người cao nhất = (TP+TN)/182; ghi thêm điểm vận hành giữ >= 95% cạnh gộp
best = sorted(out, key=lambda o: (-(o[2] + o[5]), o[0], o[1]))[0]
keep95 = sorted([o for o in out if o[8] >= 0.95], key=lambda o: (-o[9], o[0]))
n_best, thr_best = best[0], best[1]
write_csv("M2_pairs.csv", ["rank", "key_a", "key_b", "nhan_gop", "do_giong_ten_rieng", "du_doan_gop", "che_do", "ten_rieng_a", "ten_rieng_b"], detail[(n_best, thr_best)])
fn_list = [d for d in detail[(n_best, thr_best)] if d[3] and not d[5]]
fp_list = [d for d in detail[(n_best, thr_best)] if (not d[3]) and d[5]]
res = {"so_cap": len(rows), "cap_da_gop_san_boi_luat_chung_khong_vao_ma_tran": len(already), "nhan_chu_du_an": dict(labels), "nhan_goc": dict(raw_labels), "N_chon": n_best, "nguong": thr_best,
       "ma_tran": {"TP": best[2], "FN": best[3], "FP": best[4], "TN": best[5]}, "recall_canh_gop": best[8], "ti_le_tu_loai": best[9],
       "dong_y_voi_nhan_nguoi": round((best[2] + best[5]) / len(rows), 4),
       "dong_y_neu_khong_dung_M2_gop_tat_ca": round(161 / 182, 4),
       "diem_giu_95pct_canh_gop": (dict(zip(["N","nguong","TP","FN","FP","TN"], keep95[0][:6])) if keep95 else None),
       "FN_vi_du": [(d[1], d[2], d[4]) for d in fn_list[:8]], "FP_vi_du": [(d[1], d[2], d[4]) for d in fp_list[:8]],
       "do_giong_toan_khoa_nho_nhat": min(base_sims)}
json.dump(res, open(OUT / "M2_result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1)[:2500])
for o in out:
    if o[1] == 90.0:
        print(o)

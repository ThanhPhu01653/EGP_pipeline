"""Tính độ đồng thuận giữa hai người chấm độc lập và độ chính xác của nhãn \"hàng tương tự\" (task 19/12, Việc 2).

Đầu vào: hai tệp đã chấm (mau_cham_doc_lap_nguoi_1.xlsx, _nguoi_2.xlsx, cột I = nhãn: đúng / không / chưa rõ), khoa_mau.csv.
Chạy lần 1 (chưa có nhãn thống nhất):
    python tinh_dong_thuan.py --nguoi1 N1.xlsx --nguoi2 N2.xlsx
  -> tỷ lệ đồng ý, Cohen's kappa (3 nhãn; và gộp \"không\" với \"chưa rõ\"), khoảng tin cậy 95% bootstrap (seed cố định), ma trận nhầm lẫn,
     danh sách dòng bất đồng `bat_dong.csv` để hai người thống nhất lại (điền cột nhan_thong_nhat rồi lưu thành thong_nhat.csv: ma_dong,nhan_thong_nhat).
Chạy lần 2:
    python tinh_dong_thuan.py --nguoi1 N1.xlsx --nguoi2 N2.xlsx --thong-nhat thong_nhat.csv
  -> thêm độ chính xác chặt và lỏng + Wilson 95%, tổng, theo nhóm hàng thô và theo cũ/mới.
Định nghĩa: độ chính xác CHẶT = đúng / tất cả dòng (\"chưa rõ\" tính là không đạt); LỎNG = đúng / (đúng + không), BỎ dòng \"chưa rõ\" khỏi mẫu số (cùng định nghĩa với kiểm thử 20 mặt hàng; \"chưa rõ\" không tính là đạt).
Khoảng Wilson coi các dòng độc lập; vì mỗi mặt hàng có tới 3 dòng nên có thêm khoảng bootstrap theo mặt hàng (lấy mẫu lại cả mặt hàng) để so.
Chỉ cần numpy, openpyxl (đã có trong .venv-docker).
"""
import argparse, csv, math, random, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import openpyxl

SEED = 20261219
NHAN = ("đúng", "không", "chưa rõ")
ALIAS = {"đúng": "đúng", "dung": "đúng", "đ": "đúng", "không": "không", "khong": "không", "chưa rõ": "chưa rõ", "chua ro": "chưa rõ", "chưa rõ ": "chưa rõ"}
HERE = Path(__file__).resolve().parent


def doc_nhan(path):
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
    rows = list(ws.iter_rows(values_only=True))
    kq, ghichu, thieu, la = {}, {}, [], []
    for r in rows[1:]:
        if not r or not r[0]: continue
        ma, nh = str(r[0]).strip(), (str(r[8]).strip().lower() if r[8] is not None else "")
        if not nh: thieu.append(ma); continue
        if nh not in ALIAS: la.append((ma, nh)); continue
        kq[ma] = ALIAS[nh]; ghichu[ma] = r[9] or ""
    return kq, ghichu, thieu, la, {str(r[0]).strip(): r for r in rows[1:] if r and r[0]}


def kappa(a, b, nhan=NHAN):
    n = len(a)
    if n == 0: return float("nan")
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] / n * cb[k] / n for k in nhan)
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def boot_kappa(a, b, nhan, B=5000):
    rng = np.random.default_rng(SEED)
    a, b = np.array(a), np.array(b); n = len(a); ks = []
    for _ in range(B):
        i = rng.integers(0, n, n)
        k = kappa(a[i].tolist(), b[i].tolist(), nhan)
        if not math.isnan(k): ks.append(k)
    return (float(np.percentile(ks, 2.5)), float(np.percentile(ks, 97.5)), len(ks)) if ks else (float("nan"),) * 2 + (0,)


def wilson(x, n, z=1.959964):
    if n == 0: return (float("nan"), float("nan"))
    p = x / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def boot_cum(rows, num, den, B=5000):
    """Bootstrap theo mặt hàng (cụm): lấy mẫu lại các mặt hàng, tính lại tỷ số tổng(num)/tổng(den). Trả khoảng 95% (nan nếu mẫu số 0)."""
    cum = defaultdict(lambda: [0, 0])
    for r in rows:
        c = cum[r["stt_vidu"]]; c[0] += 1 if num(r) else 0; c[1] += 1 if den(r) else 0
    ks = list(cum); rng = random.Random(SEED); vals = []
    for _ in range(B):
        s = [cum[rng.choice(ks)] for _ in ks]
        d = sum(x[1] for x in s)
        if d: vals.append(sum(x[0] for x in s) / d)
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))) if vals else (float("nan"), float("nan"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nguoi1", required=True); ap.add_argument("--nguoi2", required=True)
    ap.add_argument("--khoa", default=str(HERE / "khoa_mau.csv")); ap.add_argument("--thong-nhat")
    ap.add_argument("--out", default=str(HERE / "ket_qua_cham")); ap.add_argument("--boot", type=int, default=5000)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    khoa = {r["ma_dong"]: r for r in csv.DictReader(open(a.khoa, encoding="utf-8-sig"))}
    l1, g1, t1, x1, raw1 = doc_nhan(a.nguoi1); l2, g2, t2, x2, _ = doc_nhan(a.nguoi2)
    loi = []
    for who, t, x in (("người 1", t1, x1), ("người 2", t2, x2)):
        if t: loi.append(f"{who}: {len(t)} dòng chưa có nhãn: {', '.join(t[:10])}")
        if x: loi.append(f"{who}: {len(x)} nhãn lạ: {x[:5]}")
    chung = sorted(set(l1) & set(l2) & set(khoa))
    L = [f"# Đồng thuận hai người chấm (tính {len(chung)}/{len(khoa)} dòng có đủ nhãn của cả hai)", ""]
    if loi: L += ["**Cảnh báo:**"] + [f"- {x}" for x in loi] + [""]
    x, y = [l1[m] for m in chung], [l2[m] for m in chung]
    po = sum(p == q for p, q in zip(x, y)) / len(x)
    k3 = kappa(x, y); lo3, hi3, n3 = boot_kappa(x, y, NHAN, a.boot)
    g = lambda v: "không" if v in ("không", "chưa rõ") else "đúng"
    x2c, y2c = [g(v) for v in x], [g(v) for v in y]
    k2 = kappa(x2c, y2c, ("đúng", "không")); lo2, hi2, n2 = boot_kappa(x2c, y2c, ("đúng", "không"), a.boot)
    L += [f"- Tỷ lệ đồng ý: {po:.1%} ({sum(p == q for p, q in zip(x, y))}/{len(x)}).",
          f"- Cohen's kappa, 3 nhãn: {k3:.3f} (khoảng 95% bootstrap theo dòng {lo3:.3f} đến {hi3:.3f}; {a.boot} lần lấy mẫu lại, seed {SEED}, {n3} lần tính được).",
          f"- Cohen's kappa, gộp \"không\" với \"chưa rõ\" (2 nhãn: đúng / không đúng): {k2:.3f} (khoảng 95% {lo2:.3f} đến {hi2:.3f}).",
          "- Cách đọc kappa (Landis và Koch, quy ước tham khảo): < 0,20 yếu; 0,21–0,40 vừa phải thấp; 0,41–0,60 trung bình; 0,61–0,80 khá; > 0,80 rất tốt. Kappa thấp khi một nhãn chiếm gần hết dòng, kể cả khi tỷ lệ đồng ý cao: xem ma trận.", "",
          "## Ma trận nhầm lẫn (hàng = người 1, cột = người 2)", "", "| | " + " | ".join(NHAN) + " | tổng |", "|---|" + "---|" * (len(NHAN) + 1)]
    cm = Counter(zip(x, y))
    for r in NHAN: L.append(f"| **{r}** | " + " | ".join(str(cm[(r, c)]) for c in NHAN) + f" | {sum(cm[(r, c)] for c in NHAN)} |")
    L.append("| tổng | " + " | ".join(str(sum(cm[(r, c)] for r in NHAN)) for c in NHAN) + f" | {len(x)} |")
    with open(out / "ma_tran_nham_lan.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["nguoi1\\nguoi2", *NHAN])
        for r in NHAN: w.writerow([r, *[cm[(r, c)] for c in NHAN]])
    bd = [m for m in chung if l1[m] != l2[m]]
    with open(out / "bat_dong.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["ma_dong", "mat_hang_can_mua", "don_vi", "ten_goc_trung_thau", "hang", "model", "quy_cach", "nhan_nguoi_1", "ghi_chu_nguoi_1", "nhan_nguoi_2", "ghi_chu_nguoi_2", "nhan_thong_nhat"])
        for m in bd:
            r = raw1[m]; w.writerow([m, r[1], r[2], r[3], r[4], r[5], r[6], l1[m], g1[m], l2[m], g2[m], ""])
    L += ["", f"Dòng bất đồng: {len(bd)} (`bat_dong.csv`; hai người thống nhất, điền cột `nhan_thong_nhat`, lưu `thong_nhat.csv` với hai cột ma_dong,nhan_thong_nhat).", ""]

    # --- nhãn thống nhất = nhãn chung khi đồng ý + nhãn trong thong_nhat.csv khi bất đồng ---
    if a.thong_nhat:
        tn = {r["ma_dong"]: r["nhan_thong_nhat"].strip().lower() for r in csv.DictReader(open(a.thong_nhat, encoding="utf-8-sig"))}
        lab = {m: (l1[m] if l1[m] == l2[m] else ALIAS.get(tn.get(m, ""))) for m in chung}
        thieu = [m for m, v in lab.items() if v is None]
        if thieu: L += [f"**Cảnh báo:** {len(thieu)} dòng bất đồng chưa có nhãn thống nhất, bị bỏ khỏi phần độ chính xác: {', '.join(thieu[:10])}", ""]
        rows = [dict(khoa[m], nhan=lab[m]) for m in chung if lab[m]]
        L += ["## Độ chính xác của nhãn \"hàng tương tự\" (nhãn thống nhất)", "",
              "Chặt = đúng / tất cả dòng (chưa rõ tính không đạt). Lỏng = đúng / (đúng + không): BỎ dòng chưa rõ khỏi mẫu số, cùng định nghĩa với kiểm thử 20 mặt hàng. Wilson 95% coi dòng độc lập (lỏng theo mẫu số mới); cột \"bootstrap mặt hàng\" lấy mẫu lại cả mặt hàng (mỗi mặt hàng tối đa 3 dòng).", "",
              "| Nhóm | Số dòng | Đúng | Chưa rõ | Không | Chặt | Wilson 95% chặt | Mẫu số lỏng | Lỏng | Wilson 95% lỏng | Bootstrap mặt hàng chặt | Bootstrap mặt hàng lỏng |", "|---|---:|---:|---:|---:|---:|---|---:|---:|---|---|---|"]
        csvrows = []
        def dong(ten, rs):
            n = len(rs)
            if n == 0: return
            d = sum(r["nhan"] == "đúng" for r in rs); cr = sum(r["nhan"] == "chưa rõ" for r in rs); kh = n - d - cr
            nl = d + kh                                      # mẫu số lỏng: bỏ dòng "chưa rõ"
            w1, w2 = wilson(d, n), wilson(d, nl)
            b1 = boot_cum(rs, lambda r: r["nhan"] == "đúng", lambda r: True, a.boot); b2 = boot_cum(rs, lambda r: r["nhan"] == "đúng", lambda r: r["nhan"] != "chưa rõ", a.boot)
            lo_ = d / nl if nl else float("nan")
            L.append(f"| {ten} | {n} | {d} | {cr} | {kh} | {d / n:.1%} | {w1[0]:.1%}–{w1[1]:.1%} | {nl} | {lo_:.1%} | {w2[0]:.1%}–{w2[1]:.1%} | {b1[0]:.1%}–{b1[1]:.1%} | {b2[0]:.1%}–{b2[1]:.1%} |")
            csvrows.append([ten, n, d, cr, kh, d / n, *w1, nl, lo_, *w2, *b1, *b2])
        dong("Tất cả", rows)
        for key, tit in (("nhom_tho", "Nhóm"), ("cu_moi", "Mặt hàng")):
            for v in sorted({r[key] for r in rows}): dong(f"{tit}: {v}", [r for r in rows if r[key] == v])
        for v in sorted({(r["nhom_tho"], r["cu_moi"]) for r in rows}): dong(f"{v[0]} × {v[1]}", [r for r in rows if (r["nhom_tho"], r["cu_moi"]) == v])
        with open(out / "do_chinh_xac.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f); w.writerow(["nhom", "so_dong", "dung", "chua_ro", "khong", "chat", "chat_wilson_thap", "chat_wilson_cao", "mau_so_long", "long", "long_wilson_thap", "long_wilson_cao", "chat_boot_thap", "chat_boot_cao", "long_boot_thap", "long_boot_cao"]); w.writerows(csvrows)
        with open(out / "nhan_thong_nhat_day_du.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
        L += ["", "Nhóm có dưới 30 dòng: khoảng tin cậy rộng, chỉ đọc như dấu hiệu, không so sánh chặt giữa các nhóm."]
    (out / "ket_qua_dong_thuan.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()

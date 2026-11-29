"""Tính tỷ lệ đúng và khoảng tin cậy Wilson 95% sau khi chủ dự án điền cột `dung_sai` trong sample_to_review.csv.

Đã chạy 17/11 trên sample_reviewed.csv (kết quả: accuracy_result.md).
Chạy: cd /project && .venv-docker/bin/python reports/accuracy_sample_identity_v2/evaluate_accuracy.py [đường_dẫn_csv_đã_điền]
Ghi: accuracy_result.csv cạnh file mẫu (hoặc cạnh file được truyền vào).

Giá trị hợp lệ của `dung_sai`: Đ (đúng), S (sai), ? (không chắc); để trống = chưa soát. Độ chính xác = Đ / (Đ + S); `?` và trống tách riêng,
KHÔNG vào mẫu số. Mỗi tầng tính riêng (cột `tang`): B_nhom (cụm duyệt theo nhóm hoặc ngoài merge_review_v3), B_tay (cụm duyệt tay), A_don_vi.
Thêm một dòng `B_tong_uoc_luong`: ước lượng cho toàn quần thể B bằng trọng số quy mô quần thể từng tầng (đọc từ draw_summary.json);
khoảng tin cậy của dòng này là GẦN ĐÚNG (xấp xỉ chuẩn, p được hiệu chỉnh (k+1)/(n+2) khi tính sai số) nên chỉ dùng để tham khảo.
Tiêu chí soát (đề xuất, chủ dự án chốt) nằm trong README.md.
"""
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
NORM = {"đ": "Đ", "d": "Đ", "s": "S", "?": "?", "": ""}


def wilson(k, n, z=1.96):
    """Khoảng Wilson 95% cho tỷ lệ k/n; n = 0 -> (nan, nan)."""
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def count_labels(rows, stratum_col="tang", label_col="dung_sai"):
    """-> {tầng: {"Đ": int, "S": int, "?": int, "": int}}; giá trị lạ thì thoát với thông báo (không đoán)."""
    bad = [(r["source_id"], r[label_col]) for r in rows if r[label_col].strip().lower() not in NORM]
    if bad:
        sys.exit(f"{label_col}: giá trị không hợp lệ (chỉ Đ/S/?/trống): {bad[:10]} ... tổng {len(bad)}")
    cnt = defaultdict(lambda: {"Đ": 0, "S": 0, "?": 0, "": 0})
    for r in rows:
        cnt[r[stratum_col]][NORM[r[label_col].strip().lower()]] += 1
    return cnt


def stratified_estimate(counts, pools, z=1.96):
    """Ước lượng tỷ lệ đúng cho nhiều tầng: p = sum(W_h p_h), W_h = N_h / sum N. Trả (p, thấp, cao) hoặc None nếu tầng nào chưa có Đ+S."""
    total = sum(pools[h] for h in counts)
    p = var = 0.0
    for h, d in counts.items():
        n = d["Đ"] + d["S"]
        if n == 0:
            return None
        w = pools[h] / total
        p += w * d["Đ"] / n
        padj = (d["Đ"] + 1) / (n + 2)
        var += w * w * padj * (1 - padj) / n
    se = math.sqrt(var)
    return p, max(0.0, p - z * se), min(1.0, p + z * se)


def evaluate(src):
    rows = list(csv.DictReader(open(src, encoding="utf-8-sig", newline="")))
    cnt = count_labels(rows)
    lines = [["tang", "dung", "sai", "khong_chac", "chua_dien", "do_chinh_xac_pct", "wilson95_thap", "wilson95_cao", "ghi_chu"]]
    for t in sorted(cnt):
        d = cnt[t]
        n = d["Đ"] + d["S"]
        lo, hi = wilson(d["Đ"], n)
        lines.append([t, d["Đ"], d["S"], d["?"], d[""], f"{100 * d['Đ'] / n:.1f}" if n else "", "" if n == 0 else f"{100 * lo:.1f}", "" if n == 0 else f"{100 * hi:.1f}", ""])
    summary_path = HERE / "draw_summary.json"
    b = {t: cnt[t] for t in ("B_nhom", "B_tay") if t in cnt}
    if len(b) == 2 and summary_path.exists():
        q = json.loads(summary_path.read_text(encoding="utf-8"))["quan_the"]
        pools = {"B_nhom": q["B_nhom (duyệt theo nhóm + ngoài review)"], "B_tay": q["B_tay"]}
        est = stratified_estimate(b, pools)
        if est:
            lines.append(["B_tong_uoc_luong", "", "", "", "", f"{100 * est[0]:.1f}", f"{100 * est[1]:.1f}", f"{100 * est[2]:.1f}",
                          f"trọng số quần thể B_nhom {pools['B_nhom']}, B_tay {pools['B_tay']}; khoảng gần đúng"])
    out = Path(src).with_name("accuracy_result.csv")
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(lines)
    print(f"== {Path(src).name} -> {out.name}")
    for line in lines:
        print("\t".join(map(str, line)))


if __name__ == "__main__":
    evaluate(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "sample_to_review.csv")

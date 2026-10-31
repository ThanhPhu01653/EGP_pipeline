"""Tính độ chính xác sau khi người soát điền file mẫu (CHƯA CÓ kết quả soát thật khi viết script này).
Chạy: cd /project && .venv-docker/bin/python reports/accuracy_sample_v1/evaluate_accuracy.py [đường_dẫn_csv_mẫu_tầng_4]

Hai file mẫu, mỗi file tính riêng nếu tồn tại:
  - sample_to_review.csv        (cột hang_dung, don_vi_dung, xuat_xu_dung, nhom_dong_nhat; tầng = tang_mau)  -> accuracy_result.csv
  - product_group_sample.csv    (cột nhom_dung; tầng = product_group_source)                                 -> accuracy_result_product_group.csv
Giá trị hợp lệ: Đ (đúng), S (sai), ? (không chắc); để trống = chưa soát/không áp dụng.
Độ chính xác = Đ / (Đ + S); '?' và trống tách riêng, KHÔNG tính vào mẫu số. Khoảng tin cậy Wilson 95%.
Chỉ tầng rút ngẫu nhiên đều (A_identified_bat_ky; hoặc từng nguồn gán của file nhóm hàng) mới ngoại suy được về quần thể
của tầng đó; dòng 'TẤT_CẢ_TẦNG' bị lệch vì các tầng được chọn có chủ đích."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import csv, math, sys
from collections import defaultdict
from pathlib import Path
OUT = project_root() / "reports/accuracy_sample_v1"
NORM = {"đ": "Đ", "d": "Đ", "s": "S", "?": "?", "": ""}

def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h

def evaluate(src, cols, stratum_col, out_name):
    rows = list(csv.DictReader(open(src, encoding="utf-8-sig")))
    bad = [(r["id"], c, r[c]) for r in rows for c in cols for _ in [0] if r[c].strip().lower() not in NORM]
    if bad:
        sys.exit(f"{src.name}: giá trị không hợp lệ (chỉ Đ/S/?/trống): {bad[:10]} ... tổng {len(bad)}")
    cnt = defaultdict(lambda: defaultdict(lambda: {"Đ": 0, "S": 0, "?": 0, "": 0}))
    for r in rows:
        for c in cols:
            v = NORM[r[c].strip().lower()]
            cnt[r[stratum_col]][c][v] += 1; cnt["TẤT_CẢ_TẦNG"][c][v] += 1
    lines = [["tang_mau", "cot", "dung", "sai", "khong_chac", "chua_dien", "do_chinh_xac_pct", "wilson95_thap", "wilson95_cao"]]
    for t in sorted(cnt, key=lambda x: (x == "TẤT_CẢ_TẦNG", x)):
        for c in cols:
            d = cnt[t][c]; n = d["Đ"] + d["S"]
            lo, hi = wilson(d["Đ"], n)
            lines.append([t, c, d["Đ"], d["S"], d["?"], d[""], f"{100 * d['Đ'] / n:.1f}" if n else "", "" if n == 0 else f"{100 * lo:.1f}", "" if n == 0 else f"{100 * hi:.1f}"])
    with open(OUT / out_name, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(lines)
    print(f"== {src.name} -> {out_name}")
    for l in lines: print("\t".join(map(str, l)))

main_src = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "sample_to_review.csv"
if main_src.exists():
    evaluate(main_src, ["hang_dung", "don_vi_dung", "xuat_xu_dung", "nhom_dong_nhat"], "tang_mau", "accuracy_result.csv")
pg_src = OUT / "product_group_sample.csv"
if pg_src.exists():
    evaluate(pg_src, ["nhom_dung"], "product_group_source", "accuracy_result_product_group.csv")

"""Kiểm tra SAU của task tên hiển thị v2 (đọc bảng làm việc data/work_display_0612.duckdb sau build_work.py + tinh_moi.py; chỉ đọc):
 1. không mất token định danh của tên cũ (tiêu chí display_name_token_mat.csv: display_names.identifying_tokens) -> token_mat.csv
 2. tìm kiếm không hụt: 3 truy vấn của Power BI + bản không dấu, cột cũ (đúng cột Power BI đang dùng) so với cột tìm kiếm mới -> tim_kiem.csv
 3. 30 ví dụ viết hoa toàn bộ trước/sau (KHÔNG áp) -> viet_hoa_30.csv
 4. mẫu 60 dòng cho chủ dự án chấm -> mau_soat.csv (hạt giống 20261206; theo trọng số số dòng fact)
 5. nếu phân loại loại hàng bằng tên MỚI thì đổi bao nhiêu sản phẩm (chỉ đo, không áp) -> phan_loai_ten_moi.csv
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/display_names_v2/kiem_sau.py"""
import collections
import csv
import random
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import display_clean as D   # noqa: E402
import display_names as DN   # noqa: E402
from loai_hang import default_catalog   # noqa: E402

WORK = ROOT / "data" / "work_display_0612.duckdb"
OUT = Path(__file__).resolve().parent
SEED = 20261206
QUERIES = ["túi đựng nước tiểu", "roche", "09175130190", "tui dung nuoc tieu"]


def wr(path, rows, fields):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)


def main():
    con = duckdb.connect(str(WORK), read_only=True)
    con.execute("SET memory_limit='1GB'")
    con.execute("SET threads=1")
    rules, labels = D.load_rules(), D.LabelSet.load()
    sp = con.execute("""select g.comparison_key, g.manufacturer_key, g.ten_thiet_bi, g.model_goc, g.ten_hien_thi old_ten, g.n_fact, x.ten_cu, x.ten_moi, x.ten_tim_kiem_gold, x.model_hien_thi, x.model_tim_kiem
                        from g_sp g join n_sp x using (comparison_key) where g.product_key <> -1""").fetchall()
    hang = {r[0]: r for r in con.execute("select h.manufacturer_key, h.ten_hien_thi, h.n_fact, x.ten_hien_thi, x.hang_tim_kiem, x.la_nhieu_hang from g_hang h join n_hang x using (manufacturer_key)").fetchall()}
    print("sản phẩm:", len(sp), "| hãng:", len(hang))

    # 1. token định danh
    lost, rows_lost = [], 0
    for ck, mk, raw, model, old, n, ten_cu, ten_moi, *_ in sp:
        ids = DN.identifying_tokens(D._nfc(old or ""))          # so trên NFC: tên cũ dạng tổ hợp (NFD) tách sai token ('khơ', 'phu')
        miss = sorted(ids - set(DN.name_tokens(ten_moi or "")))
        if miss:
            lost.append({"comparison_key": ck, "ten_hien_thi_cu": old, "ten_hien_thi_moi": ten_moi, "token_dinh_danh_bi_mat": " ".join(miss), "so_dong": n})
            rows_lost += n
    lost.sort(key=lambda r: -r["so_dong"])
    wr(OUT / "token_mat.csv", lost, ["comparison_key", "ten_hien_thi_cu", "ten_hien_thi_moi", "token_dinh_danh_bi_mat", "so_dong"])
    print(f"1. mất token định danh: {len(lost)} sản phẩm, {rows_lost} dòng fact")
    for r in lost[:10]:
        print("   ", r["so_dong"], "|", r["ten_hien_thi_cu"], "->", r["ten_hien_thi_moi"], "|", r["token_dinh_danh_bi_mat"])

    # 2. tìm kiếm: cột cũ = đúng cột Power BI đang dùng (ten_tim_kiem = ten_hien_thi; ten_tim_hang = dim_hang.ten_hien_thi; model_tim_kiem = model_goc), tìm 'chứa' không phân biệt hoa thường
    res = []
    for q in QUERIES:
        ql = q.lower()
        sets = {}
        sets[("Tên", "cũ")] = {r[0] for r in sp if ql in (r[4] or "").lower()}
        sets[("Tên", "mới")] = {r[0] for r in sp if ql in (r[8] or "")}
        sets[("Hãng", "cũ")] = {r[0] for r in sp if r[1] in hang and ql in (hang[r[1]][1] or "").lower()}
        sets[("Hãng", "mới")] = {r[0] for r in sp if r[1] in hang and ql in (hang[r[1]][4] or "")}
        sets[("Model", "cũ")] = {r[0] for r in sp if ql in (r[3] or "").lower()}
        sets[("Model", "mới")] = {r[0] for r in sp if ql in (r[10] or "")}
        for box in ("Tên", "Hãng", "Model"):
            old, new = sets[(box, "cũ")], sets[(box, "mới")]
            res.append({"truy_van": q, "o_tim": box, "so_san_pham_cot_cu": len(old), "so_san_pham_cot_moi": len(new), "cot_cu_nam_trong_cot_moi": old <= new, "mat": len(old - new), "them": len(new - old)})
    # truy vấn không dấu so với tập của truy vấn CÓ dấu trên cột cũ
    base = {(r["o_tim"]): r for r in res if r["truy_van"] == "túi đựng nước tiểu"}
    for r in res:
        if r["truy_van"] == "tui dung nuoc tieu":
            r["ghi_chu"] = f"cột cũ có dấu 'túi đựng nước tiểu' = {base[r['o_tim']]['so_san_pham_cot_cu']} sản phẩm"
    wr(OUT / "tim_kiem.csv", res, ["truy_van", "o_tim", "so_san_pham_cot_cu", "so_san_pham_cot_moi", "cot_cu_nam_trong_cot_moi", "mat", "them", "ghi_chu"])
    print("2. tìm kiếm:")
    for r in res:
        print("   ", r["truy_van"], r["o_tim"], "cũ", r["so_san_pham_cot_cu"], "mới", r["so_san_pham_cot_moi"], "mất", r["mat"], "thêm", r["them"])
    # bao hàm theo đúng nghĩa của task: cột mới (truy vấn có dấu) phải chứa cột cũ (truy vấn có dấu); và bản không dấu của cột mới phải chứa cột cũ có dấu
    ql = "túi đựng nước tiểu"
    plain_new = {r[0] for r in sp if D.fold(ql) in (r[8] or "")}
    plain_old = {r[0] for r in sp if ql in (r[4] or "").lower()}
    print("   bản không dấu trên cột mới chứa tập cột cũ có dấu:", plain_old <= plain_new, "|", len(plain_old), "->", len(plain_new))

    # 3. viết hoa toàn bộ: 30 ví dụ
    caps = [r for r in sp if "viet_hoa" in D.error_kinds("ten", r[7] or "", labels, rules)]
    rnd = random.Random(SEED)
    pick = []
    pool = caps[:]
    while pool and len(pick) < 30:
        w = [max(x[5], 1) for x in pool]
        c = rnd.choices(range(len(pool)), weights=w)[0]
        pick.append(pool.pop(c))
    wr(OUT / "viet_hoa_30.csv", [{"comparison_key": r[0], "truoc": r[7], "sau_de_xuat_khong_ap": D.sentence_case_preview(r[7], rules), "so_dong": r[5], "nhan_duyet": ""} for r in pick], ["comparison_key", "truoc", "sau_de_xuat_khong_ap", "so_dong", "nhan_duyet"])
    print(f"3. tên viết hoa toàn bộ: {len(caps)} sản phẩm ({sum(r[5] for r in caps)} dòng); đã xuất 30 ví dụ")

    # 4. mẫu 60
    def draw(items, k):
        pool, out = items[:], []
        while pool and len(out) < k:
            c = rnd.choices(range(len(pool)), weights=[max(x["n"], 1) for x in pool])[0]
            out.append(pool.pop(c))
        return out
    h_items = []
    raw_top = {k: v for k, v in con.execute("select manufacturer_key, manufacturer_raw from (select manufacturer_key, manufacturer_raw, row_number() over (partition by manufacturer_key order by n desc, manufacturer_raw) rn from hang_raw) where rn = 1").fetchall()}
    for k, (_k, old, n, new, tim, la) in hang.items():
        h_items.append({"truong": "hãng", "goc": raw_top.get(k, ""), "cu": old, "moi": new, "n": n, "doi": "có" if old != new else "không"})
    m_items = [{"truong": "model", "goc": r[3], "cu": r[3], "moi": r[9], "n": r[5], "doi": "có" if (r[3] or "") != (r[9] or "") else "không"} for r in sp if r[3]]
    t_items = [{"truong": "tên", "goc": r[2], "cu": r[4], "moi": r[7], "n": r[5], "doi": "có" if (r[4] or "") != (r[7] or "") else "không"} for r in sp]
    sample = draw(h_items, 20) + draw(m_items, 20) + draw(t_items, 20)
    wr(OUT / "mau_soat.csv", [{"truong": s["truong"], "gia_tri_goc": (s["goc"] or "").replace("\r", ""), "hien_thi_cu": (s["cu"] or "").replace("\r", ""), "hien_thi_moi": s["moi"], "so_dong_fact": s["n"], "doi_so_voi_cu": s["doi"],
                                  "nhan (đúng / sai / chưa rõ)": ""} for s in sample], ["truong", "gia_tri_goc", "hien_thi_cu", "hien_thi_moi", "so_dong_fact", "doi_so_voi_cu", "nhan (đúng / sai / chưa rõ)"])
    print("4. mẫu 60:", collections.Counter((s["truong"], s["doi"]) for s in sample))
    # 4b. cùng cách lấy mẫu nhưng chỉ trong các giá trị ĐÃ ĐỔI (mẫu theo đúng task chỉ có ~2/60 giá trị đổi, quá ít để soát luật mới)
    changed = [s for s in h_items + m_items + t_items if s["doi"] == "có"]
    by_field = {f: [s for s in changed if s["truong"] == f] for f in ("hãng", "model", "tên")}
    sample2 = [x for f in ("hãng", "model", "tên") for x in draw(by_field[f], 20)]
    wr(OUT / "mau_soat_da_doi.csv", [{"truong": s["truong"], "gia_tri_goc": (s["goc"] or "").replace("\r", ""), "hien_thi_cu": (s["cu"] or "").replace("\r", ""), "hien_thi_moi": s["moi"], "so_dong_fact": s["n"],
                                       "nhan (đúng / sai / chưa rõ)": ""} for s in sample2], ["truong", "gia_tri_goc", "hien_thi_cu", "hien_thi_moi", "so_dong_fact", "nhan (đúng / sai / chưa rõ)"])
    print("4b. mẫu 60 trong các giá trị đã đổi:", {f: len(v) for f, v in by_field.items()})

    # 5. phân loại bằng tên mới
    cat = default_catalog(ROOT)
    cache = {}
    def cls(name):
        if name not in cache:
            cache[name] = cat.classify(name or "").ma_loai_hang
        return cache[name]
    diff = [(r[0], r[6], r[7], cls(r[6]), cls(r[7]), r[5]) for r in sp if cls(r[6]) != cls(r[7])]
    diff.sort(key=lambda x: -x[5])
    wr(OUT / "phan_loai_ten_moi.csv", [{"comparison_key": d[0], "ten_phan_loai_hien_hanh": d[1], "ten_hien_thi_moi": d[2], "loai_hang_hien_hanh": d[3], "loai_hang_neu_phan_loai_bang_ten_moi": d[4], "so_dong": d[5]} for d in diff],
       ["comparison_key", "ten_phan_loai_hien_hanh", "ten_hien_thi_moi", "loai_hang_hien_hanh", "loai_hang_neu_phan_loai_bang_ten_moi", "so_dong"])
    print(f"5. phân loại bằng tên mới (trước luật lệch giá): đổi {len(diff)} sản phẩm, {sum(d[5] for d in diff)} dòng fact")
    for d in diff[:8]:
        print("   ", d[5], "|", d[1], "->", d[2], "|", d[3], "->", d[4])


if __name__ == "__main__":
    main()

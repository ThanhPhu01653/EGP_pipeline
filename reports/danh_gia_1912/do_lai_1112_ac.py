"""Đo lại 11/12 (chỉ đọc): (a) "Đè lưỡi gỗ" theo cái, 12 tháng, bật/tắt luật lệch giá v7; (c) luật lệch giá: sản phẩm, dòng, loại hàng bị loại.
Cách đo giữ nguyên reports/loai_hang_v1/v7_evaluate.py (Q5) và sua_sau_cham_luat1.py (luật bỏ qua bao bì), chỉ đổi bảng làm việc sang Silver đóng băng
(data/work_loai_hang_1112.duckdb, dựng bằng do_lai_1112_dung_bang.py). Không sửa luật, config, src, sql.
Kiểm chéo với Gold đóng băng bằng PostgreSQL chỉ đọc (cần PGHOST=host.docker.internal): tập sản phẩm có loại hàng phải bằng dim_san_pham.ma_loai_hang.
Chạy: PGHOST=host.docker.internal PYTHONPATH=src:reports/loai_hang_v1:reports/powerbi_check .venv-docker/bin/python reports/danh_gia_1912/do_lai_1112_ac.py
Ghi: so_do_lai_1112_ac.json (DuckDB 1GB, 1 luồng)."""
import collections
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports" / "loai_hang_v1"), str(ROOT / "reports" / "powerbi_check")]
import duckdb   # noqa: E402

import gold_load as g   # noqa: E402
import loai_hang as L   # noqa: E402
import loai_hang_gia as G   # noqa: E402
import v7_common as C   # noqa: E402

OUT = Path(__file__).resolve().parent
C.WORK = ROOT / "data" / "work_loai_hang_1112.duckdb"
RATIO = g.PRICE_OUTLIER_RATIO
con = C.connect()
meta = dict(con.execute("select k, v from meta").fetchall())
print("bảng làm việc:", meta, flush=True)
prods = C.products(con)      # {comparison_key: (ten_hien_thi, hang, model_goc, base_unit, n_rows, n_clean)}

# ---- bộ gán loại hàng của config hiện hành (đúng cách gold_load.build_products: tên hiển thị luật cũ -> catalog.classify)
res = C.classify_all(L.default_catalog(ROOT), prods)
assigned = {k: v.ma_loai_hang for k, v in res.items() if v.ma_loai_hang}
stats, pair_row, _ = G.price_stats(con, assigned, "select comparison_key, base_unit, gia from clean")
skip = g.packaging_units()
before = {m.comparison_key: m for m in G.find_mismatches(stats, pair_row, RATIO)}              # không bỏ qua bao bì
after = {m.comparison_key: m for m in G.find_mismatches(stats, pair_row, RATIO, skip_units=skip)}  # luật hiện hành
assert set(after) <= set(before)


def tally(ms):
    keys = list(ms)
    return {"san_pham": len(keys), "dong_identified": sum(prods[k][4] for k in keys), "loai_hang": len({ms[k].ma_loai_hang for k in keys})}


res_c = {"luat_hien_hanh_bo_qua_bao_bi": tally(after), "truoc_khi_bo_qua_bao_bi": tally(before), "duoc_giu_nho_bo_qua_bao_bi": tally({k: before[k] for k in before if k not in after}),
         "ngưỡng": RATIO, "cách_trung_vị_cặp": g.LOAI_HANG_GIA_METHOD, "đơn_vị_bao_bì": sorted(skip)}
print("(c)", res_c, flush=True)

# ---- kiểm chéo với Gold đóng băng
final = {k: v for k, v in assigned.items() if k not in after}
check = {"so_san_pham_co_loai_hang_tu_tinh_lai": len(final), "so_loai_hang": len(set(final.values()))}
try:
    import pgq
    cols, gold_rows = pgq.q("select comparison_key, ma_loai_hang from gold.dim_san_pham where ma_loai_hang is not null")
    gold = {k: v for k, v in gold_rows}
    check.update({"gold_so_san_pham_co_loai_hang": len(gold), "gold_so_loai_hang": len(set(gold.values())), "khop_hoan_toan": gold == final,
                  "chi_o_gold": len(set(gold) - set(final)), "chi_o_tinh_lai": len(set(final) - set(gold)), "khac_ma": sum(1 for k in gold if k in final and gold[k] != final[k])})
except Exception as e:   # noqa: BLE001
    check["gold"] = f"không đối chiếu được: {type(e).__name__}: {str(e)[:200]}"
print("kiểm chéo Gold:", check, flush=True)

# ---- (a) Q5 đè lưỡi gỗ / cái, 12 tháng từ mốc dữ liệu
ocon = duckdb.connect()
ocon.execute("SET memory_limit='1GB'")
ocon.execute("SET threads=1")
g.make_silver_view(ocon, "silver", g.select_silver_files(g.SILVER_DIR))
moc = ocon.execute("select max(published_date) from silver").fetchone()[0]
rows_all = ocon.execute(f"select * from ({g.clean_price_rows_sql(', s.manufacturer_key, s.origin_standard')}) where base_unit = 'cái' and published_date >= date '{moc}' - interval 12 month").fetchall()
hang_name = {r[0]: r[1] for r in con.execute("select distinct manufacturer_key, hang from prod").fetchall()}


def pct(xs, p):
    xs = sorted(xs)
    h = (len(xs) - 1) * p
    lo = int(h)
    return xs[lo] + (xs[min(lo + 1, len(xs) - 1)] - xs[lo]) * (h - lo)


def summarize(keep):
    d = [r for r in rows_all if r[0] in keep]
    xs = [r[2] for r in d]
    if not xs:
        return {"dong": 0}
    return {"dong": len(xs), "san_pham": len({r[0] for r in d}), "trung_vi": round(statistics.median(xs), 2), "trung_binh": round(statistics.fmean(xs), 2),
            "p25": round(pct(xs, .25), 2), "p75": round(pct(xs, .75), 2), "min": min(xs), "max": max(xs)}


def entered(keep_big, keep_small):
    """Dòng có trong keep_big mà không có trong keep_small: số dòng, khoảng giá, trung bình, danh sách."""
    d = [r for r in rows_all if r[0] in keep_big and r[0] not in keep_small]
    xs = [r[2] for r in d]
    out = {"dong": len(d)}
    if xs:
        out.update({"min": min(xs), "max": max(xs), "trung_binh": round(statistics.fmean(xs), 2), "san_pham": len({r[0] for r in d})})
        agg = collections.OrderedDict()
        for k, _u, gia, _d, h, o in sorted(d, key=lambda r: -r[2]):
            agg.setdefault(k, []).append(gia)
        out["chi_tiet"] = [{"ten_hien_thi": (prods[k][0] or "")[:90], "hang": hang_name.get(prods[k][1], prods[k][1]), "model": (prods[k][2] or "")[:40], "so_dong": len(v), "gia": v} for k, v in agg.items()]
    return out


de_luoi = {k for k, v in assigned.items() if v == "DE-LUOI"}          # config hiện hành, trước luật lệch giá
on = {k for k in de_luoi if k not in after}                            # luật lệch giá bật (= Gold đóng băng)
off = de_luoi                                                          # luật lệch giá tắt hoàn toàn
off_skip_only = {k for k in de_luoi if k not in before}                # luật lệch giá bật nhưng không bỏ qua bao bì (đơn vị cái không phải bao bì: kỳ vọng bằng `on`)
# tham chiếu theo cách đo cũ: catalog v6 (git 38ad878, khớp nhất ở 05/12 là 288 lần), khớp cụm dài nhất tắt
d6 = C.git_config_dir("38ad878")
cat6 = C.catalog_from(d6)
old = dict(L.FEATURES)
L.FEATURES.update(khop_dai_nhat=False)
try:
    res6 = C.classify_all(cat6, prods)
finally:
    L.FEATURES.clear()
    L.FEATURES.update(old)
C.shutil.rmtree(d6, ignore_errors=True)
v6 = {k for k, v in res6.items() if v.ma_loai_hang == "DE-LUOI"}

res_a = {"moc_du_lieu": str(moc), "cua_so": "12 tháng, đơn vị gốc 'cái', dòng sạch (clean_price_rows_sql)", "ma_loai_hang": "DE-LUOI",
         "luat_lech_gia_bat": summarize(on), "luat_lech_gia_tat": summarize(off), "dong_lot_vao_khi_tat": entered(off, on),
         "tham_chieu_v6_catalog_cu": summarize(v6), "dong_lot_vao_o_v6_so_voi_bat": entered(v6, on),
         "so_san_pham_de_luoi": {"bat": len(on), "tat": len(off), "v6": len(v6)},
         "luat_lech_gia_bat_nhung_khong_bo_qua_bao_bi": summarize(off_skip_only)}
print("(a)", json.dumps(res_a, ensure_ascii=False)[:3000], flush=True)
out = {"silver": meta, "a": res_a, "c": res_c, "kiem_cheo_gold": check}
(OUT / "so_do_lai_1112_ac.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print("xong")

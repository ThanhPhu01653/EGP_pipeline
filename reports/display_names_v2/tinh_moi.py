"""Tính tên hiển thị MỚI cho toàn bộ Silver hiện hành bằng đúng hàm của gold_load/display_clean (không viết lại luật) và ghi vào bảng làm việc data/work_display_0612.duckdb:
  n_hang(manufacturer_key, ten_hien_thi, la_nhieu_hang, hang_tim_kiem, ten_cu)
  n_sp(comparison_key, ten_cu, ten_moi, ten_tim_kiem_gold, model_hien_thi, model_tim_kiem)
Đầu vào là các bảng của build_work.py (hang_raw, name_rows, model_flags). Chạy: PYTHONPATH=src .venv-docker/bin/python reports/display_names_v2/tinh_moi.py   (DuckDB 1GB, 1 luồng)"""
import sys
import time
from pathlib import Path

import duckdb
import pyarrow as pa

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import display_clean as D   # noqa: E402
import display_names as DN   # noqa: E402
import gold_load as g   # noqa: E402
from equipment_normalization import identity as ID, identity_fixes as fx   # noqa: E402

WORK = ROOT / "data" / "work_display_0612.duckdb"


def main():
    con = duckdb.connect(str(WORK))
    con.execute("SET memory_limit='1GB'")
    con.execute("SET threads=1")
    labels, rules = D.LabelSet.load(), D.load_rules()
    ID.load_rules()
    t0 = time.time()
    raw_by_key, flags = {}, {}
    for key, raw, n, fl in con.execute("select manufacturer_key, manufacturer_raw, n, nhieu_hang from hang_raw").fetchall():
        raw_by_key.setdefault(key, {})[raw] = n
        if fl:
            flags[key] = flags.get(key, 0) + n
    over = DN.load_manufacturer_overrides(g.MANUFACTURER_OVERRIDES_CSV)
    D.CUT_LOG = []                                             # đếm biến thể bị cắt/bỏ vì ngưỡng ký tự của cột tìm kiếm (08/12)
    tab = D.manufacturer_table(raw_by_key, flags, over, labels, rules, g.bare_name_checker())
    con.execute("drop table if exists n_hang")
    con.execute("create table n_hang(manufacturer_key varchar, ten_hien_thi varchar, la_nhieu_hang boolean, hang_tim_kiem varchar, ten_cu varchar)")
    con.register("tmp_hang", pa.table({"a": list(tab), "b": [v["ten_hien_thi"] for v in tab.values()], "c": [v["la_nhieu_hang"] for v in tab.values()], "d": [v["hang_tim_kiem"] for v in tab.values()], "e": [v["ten_cu"] for v in tab.values()]}))
    con.execute("insert into n_hang select * from tmp_hang")
    cut_hang = list(D.CUT_LOG)
    print("hãng: biến thể vượt ngưỡng tìm kiếm", len(cut_hang), "(bị cắt", sum(1 for _, r in cut_hang if r >= 20), ", bỏ", sum(1 for _, r in cut_hang if r < 20), ")", flush=True)
    print("hãng:", len(tab), "| la_nhieu_hang:", sum(v["la_nhieu_hang"] for v in tab.values()), "|", round(time.time() - t0, 1), "s", flush=True)

    cur = con.cursor()
    cur.execute("select comparison_key, name_raw, model_mode, n from name_rows order by comparison_key, name_raw")

    def rows():
        while True:
            chunk = cur.fetchmany(50000)
            if not chunk:
                return
            yield from chunk
    names = {k: (cu, mo, tk) for k, cu, mo, tk in D.product_display_names_v2(rows(), labels, rules)}
    cur.close()
    print("tên sản phẩm:", len(names), "|", round(time.time() - t0, 1), "s", flush=True)
    models, cut_models = {}, []
    for k, m, share in con.execute("select comparison_key, model_raw_mode, r_mo_ta from model_flags").fetchall():
        D.CUT_LOG = []
        models[k] = D.model_fields(m, share or 0.0, labels, rules, fx.split_model_codes)
        if D.CUT_LOG:
            cut_models.append((k, list(D.CUT_LOG)))
    D.CUT_LOG = None
    n_cut = sum(1 for _, l in cut_models if any(r >= 20 for _, r in l))
    n_drop = sum(1 for _, l in cut_models if all(r < 20 for _, r in l))
    print(f"model: sản phẩm có biến thể vượt ngưỡng tìm kiếm {len(cut_models)} (cắt giữ phần đầu {n_cut}, bỏ vì còn < 20 ký tự {n_drop})", flush=True)
    print("model:", len(models), "|", round(time.time() - t0, 1), "s", flush=True)
    con.execute("drop table if exists n_sp")
    con.execute("create table n_sp(comparison_key varchar, ten_cu varchar, ten_moi varchar, ten_tim_kiem_gold varchar, model_hien_thi varchar, model_tim_kiem varchar)")
    ks = list(names)
    con.register("tmp_sp", pa.table({"a": ks, "b": [names[k][0] for k in ks], "c": [names[k][1] for k in ks], "d": [names[k][2] for k in ks],
                                     "e": [(models.get(k) or (None, None))[0] for k in ks], "f": [(models.get(k) or (None, None))[1] for k in ks]}))
    con.execute("insert into n_sp select * from tmp_sp")
    print(con.execute("select count(*), count(ten_moi), count(model_hien_thi), count(*) filter (where ten_cu is distinct from ten_moi) from n_sp").fetchone())


if __name__ == "__main__":
    main()

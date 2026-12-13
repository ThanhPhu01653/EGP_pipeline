"""Dùng chung cho các script đo loại hàng v7 (06/12). Bảng làm việc: data/work_loai_hang_0612.duckdb (dựng bằng v7_build_work.py, Silver hiện hành).
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/<script>.py   (DuckDB 1GB, 1 luồng)"""
import csv
import shutil
import tempfile
from pathlib import Path

import duckdb

import loai_hang as L

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
WORK = ROOT / "data" / "work_loai_hang_0612.duckdb"
CFG = ROOT / "config"
SEED = 20261206


def connect(read_only=True):
    con = duckdb.connect(str(WORK), read_only=read_only)
    con.execute("SET memory_limit='1GB'")
    con.execute("SET threads=1")
    return con


def rd(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def wr(path, rows, fields=None):
    rows = list(rows)
    fields = fields or (list(rows[0].keys()) if rows else [])
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)


def catalog_from(cfg_dir):
    """Catalog từ một thư mục config (cùng 14 file như default_catalog)."""
    d = Path(cfg_dir)
    return L.load_catalog(d / "loai_hang_rules.csv", d / "loai_hang_truc.csv", d / "loai_hang_phu_kien.csv", d / "loai_hang_tu_mo_dau.csv", d / "loai_hang_dau_danh_tu.csv",
                          d / "loai_hang_tu_viet.csv", d / "loai_hang_phu_dinh.csv", d / "loai_hang_nhom_dau_danh_tu.csv", d / "loai_hang_linh_vuc.csv", d / "loai_hang_nhieu_chat.csv",
                          d / "loai_hang_tu_pho_bien.csv", d / "loai_hang_muc_khong_phai_chat.csv", d / "loai_hang_tach_camel.csv", d / "loai_hang_dau_danh_tu_chan.csv")


def git_config_dir(rev="HEAD"):
    """Thư mục tạm chứa config/loai_hang_*.csv ở một commit git (mốc v6 = HEAD khi chưa sửa config), để dựng bộ luật v6 cạnh bộ luật v7."""
    import subprocess
    d = Path(tempfile.mkdtemp())
    for f in sorted(CFG.glob("loai_hang_*.csv")):
        blob = subprocess.run(["git", "show", f"{rev}:config/{f.name}"], cwd=ROOT, capture_output=True)
        if blob.returncode == 0:
            (d / f.name).write_bytes(blob.stdout)
    return d


def products(con):
    """{comparison_key: (ten_hien_thi, hang, model_goc, base_unit, n_rows, n_clean)}"""
    return {r[0]: r[1:] for r in con.execute("select comparison_key, ten_hien_thi, hang, model_goc, base_unit, n_rows, n_clean from prod").fetchall()}


def classify_all(cat, prods):
    cache, out = {}, {}
    for k, r in prods.items():
        name = r[0] or ""
        if name not in cache:
            cache[name] = cat.classify(name)
        out[k] = cache[name]
    return out


def cover(res, prods):
    """(số sản phẩm, số dòng identified, % dòng identified) của các sản phẩm có loại hàng. Tiêu chí v2–v6: họ + trục, mọi đơn vị gốc, dòng identified."""
    tot = sum(r[4] for r in prods.values())
    keys = [k for k, v in res.items() if v.ma_loai_hang]
    rows = sum(prods[k][4] for k in keys)
    return len(keys), rows, 100 * rows / tot


__all__ = ["connect", "rd", "wr", "catalog_from", "git_config_dir", "products", "classify_all", "cover", "ROOT", "OUT", "SEED", "WORK", "CFG", "L", "shutil"]

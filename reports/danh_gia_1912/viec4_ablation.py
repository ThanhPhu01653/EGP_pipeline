"""Việc 4 (task 19/12): ablation — tắt từng thành phần một (các thành phần khác giữ nguyên) và đo lại trên bộ đề, bằng SQL/DuckDB trên bản sao Gold/Silver đóng băng. CHỈ ĐỌC, không sửa code pipeline.
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/danh_gia_1912/viec4_ablation.py --bo-de reports/danh_gia_1912/bo_de_50.xlsx:trong_mau --bo-de reports/danh_gia_1912/bo_de_50_ngoai_mau.xlsx:ngoai_mau
Cách tắt (cấu hình `dg_eval.Cfg`):
 1 đơn vị: dùng đơn vị thô (unit_raw chữ thường, đúng chữ đơn vị của bộ đề) và giá theo đơn vị thô, không quy về đơn vị gốc;
 2 loại hàng: cách A (từ khóa trên tên, 12 tháng, mọi đơn vị, mọi cờ);
 3 cờ giá: giữ cả dòng price_outlier và suspected_total;
 4 cửa sổ: chỉ 12 tháng (không mở 24/36);
 5 luật lệch giá v7: trả lại loại hàng cho 123 sản phẩm bị loại ở bản cuối (v7_lech_gia.csv trừ sua_sau_cham_luat1_duoc_giu.csv; chỉ áp cho sản phẩm hiện không có loại hàng trong Gold);
 6 định danh/tên hiển thị: khóa thô (tên gốc|hãng|model|đơn vị gốc) thay product_key ở độ phủ tầng sản phẩm (1b) và ô tìm tên gốc thay cho tên hiển thị ở đường theo sản phẩm. Không ảnh hưởng thống kê theo loại hàng.
Chỉ số backtest (Việc 5) trong ablation: gộp 7 mốc T, chỉ các cặp (loại hàng, đơn vị gốc) của bộ đề; chạy được cho cấu hình 3, 4, 5 và cách A; KHÔNG chạy cho 1 và 6 (cần dựng lại theo T)."""
import argparse, json, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from dg_backtest import *
from dg_eval import *

CAU_HINH = [Cfg(), Cfg(ten="1. Tắt chuẩn hóa đơn vị (đơn vị thô)", unit_norm=False), Cfg(ten="2. Tắt lớp loại hàng (cách A, từ khóa)", loai_hang=False), Cfg(ten="3. Tắt cờ giá Tầng 3", flags=False),
            Cfg(ten="4. Tắt tự mở rộng cửa sổ (chỉ 12 tháng)", expand=False), Cfg(ten="5. Tắt luật lệch giá v7 (giữ sản phẩm bị loại)", v7=False), Cfg(ten="6. Tắt định danh/tên hiển thị (khóa thô)", raw_key=True)]
BT_OPTS = {"Hệ thống đầy đủ": dict(), "3. Tắt cờ giá Tầng 3": dict(flags=False), "4. Tắt tự mở rộng cửa sổ (chỉ 12 tháng)": dict(expand=False), "5. Tắt luật lệch giá v7 (giữ sản phẩm bị loại)": dict(v7=False)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--bo-de", action="append", required=True); a = ap.parse_args()
    con = connect(); build_base(con)
    bt = {k: chay_tat_ca(con, **o)[0] for k, o in BT_OPTS.items()}
    for spec in a.bo_de:
        path, ten = spec.rsplit(":", 1)
        items = doc_bo_de(path if Path(path).is_absolute() else ROOT / path)
        pairs = pd.DataFrame([dict(ma=i["ma"], base_unit=i["bu"]) for i in items if i["ma"] and i["bu"]]).drop_duplicates()
        rows = []
        for cfg in CAU_HINH:
            res = [evaluate_item(con, it, cfg) for it in items]
            t = tong_hop(res)
            r = {"cau_hinh": cfg.ten, **t}
            if cfg.ten in bt:
                dd = bt[cfg.ten].merge(pairs, on=["ma", "base_unit"]); s = tom_tat(dd, "")
                r.update(bt_so_dong=s["so_dong"], bt_trong=s.get("trong_p25_p75"), bt_mdape=s.get("mdape_trung_vi"))
            if cfg.loai_hang is False:                        # cách A trong backtest: P25–P75 của từ khóa, mỗi mốc T
                full = bt["Hệ thống đầy đủ"]; hits, errs = [], []
                for it in items:
                    if not it["ma"] or not it["bu"]: continue
                    for T, gt in full[(full.ma == it["ma"]) & (full.base_unit == it["bu"])].groupby("T"):
                        n_a, a25, amed, a75 = co_so_tu_khoa(con, nfc_lower(it["ten"]).strip(), T)
                        if n_a >= 3: hits += list((gt.gia >= a25) & (gt.gia <= a75)); errs += list((amed - gt.gia).abs() / gt.gia)
                r.update(bt_so_dong=len(hits), bt_trong=float(np.mean(hits)) if hits else None, bt_mdape=float(np.median(errs)) if errs else None)
            rows.append(r)
        df = pd.DataFrame(rows)
        base = df.iloc[0]
        for c in [c for c in df.columns if c not in ("cau_hinh", "so_mat_hang") and not c.startswith("nhan:")] + [c for c in df.columns if c.startswith("nhan:")]:
            if c in ("bt_so_dong",): continue
            df["chenh_" + c] = pd.to_numeric(df[c], errors="coerce") - pd.to_numeric(base[c], errors="coerce")
        df.to_csv(OUT / f"viec4_ablation_{ten}.csv", index=False, encoding="utf-8-sig")
        print(ten); print(df[["cau_hinh", "ch1a_gia_tang_loai_hang", "ch1b_xuong_tang_san_pham", "ch2a_mat_hang_co_gia", "ch2b_ti_le_thanh_tien", "cung_don_vi_tb", "p75_p25_trung_vi", "bt_trong", "bt_mdape"]].round(3).to_string())


if __name__ == "__main__":
    main()

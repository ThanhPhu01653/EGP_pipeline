"""Việc 5 (task 19/12): backtest khoảng P25–P75. CHỈ ĐỌC. Định nghĩa và giới hạn: xem docstring dg_backtest.py.
Mốc T: 01/01, 01/04, 01/07, 01/10 năm 2025; 01/01, 01/04, 01/07 năm 2026 (7 mốc). Kiểm: dòng đăng trong 3 tháng sau T, đơn vị gốc, giá gốc > 0, thuộc cặp (loại hàng, đơn vị gốc) có >= 3 dòng sạch trước T.
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/danh_gia_1912/viec5_backtest.py --bo-de reports/danh_gia_1912/bo_de_50.xlsx:trong_mau --bo-de reports/danh_gia_1912/bo_de_50_ngoai_mau.xlsx:ngoai_mau"""
import argparse, json, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from dg_backtest import *
from dg_eval import label  # noqa


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--bo-de", action="append", required=True, help="duong_dan.xlsx:ten"); a = ap.parse_args()
    con = connect(); build_base(con)
    ghi = {}
    # --- kiểm: tính lại cờ giá bằng mọi dòng phải tái hiện cờ của Gold ---
    con.execute("create or replace temp table fl0 as " + flags_sql(None))
    kt = con.execute("select count(*) tong, sum((f.price_flag = fl0.flag_t)::int) khop from f2 f join fl0 using (fact_id)").fetchall()[0]
    ghi["kiem_tai_hien_co_gia_gold"] = dict(tong=kt[0], khop=int(kt[1]))
    print("tái hiện cờ giá Gold:", ghi["kiem_tai_hien_co_gia_gold"])
    d, pr = chay_tat_ca(con)
    nhom = {r[0]: ({"Hóa chất, sinh phẩm xét nghiệm": "Hóa chất", "Máy, thiết bị y tế": "Thiết bị", "Linh kiện, phụ kiện máy": "Thiết bị"}.get(r[1], "Vật tư")) for r in con.execute("select ma_loai_hang, nhom_hang from lh where ma_loai_hang is not null").fetchall()}
    d["nhom"] = d.ma.map(nhom).fillna("Vật tư"); pr["nhom"] = pr.ma.map(nhom).fillna("Vật tư")
    d["nhom_co"] = d.apply(lambda r: "bị cờ giá (price_outlier / suspected_total)" if r.co_ca else ("cờ none" if r.price_flag == "none" else "cờ khác (no_group / not_evaluated)"), axis=1)
    # --- bảng tổng hợp: toàn bộ cặp ---
    ts = [tom_tat(d, "Tất cả")]
    for g in ("Hóa chất", "Vật tư", "Thiết bị"): ts.append(tom_tat(d[d.nhom == g], "nhóm: " + g))
    for g in sorted(d.nhom_co.unique()): ts.append(tom_tat(d[d.nhom_co == g], "dòng " + g))
    pd.DataFrame(ts).to_csv(OUT / "viec5_tong_hop.csv", index=False, encoding="utf-8-sig")
    theoT = []
    for T, g in d.groupby("T"):
        T = T.date() if hasattr(T, "date") else T; t = tom_tat(g, str(T)); t["so_cap_du_lieu"] = int((pr[pr["T"] == T].n >= 3).sum()); t["so_cap_co_dong_kiem"] = int(g.groupby(["ma", "base_unit"]).ngroups); theoT.append(t)
    pd.DataFrame(theoT).to_csv(OUT / "viec5_theo_moc_T.csv", index=False, encoding="utf-8-sig")
    # --- theo cặp (gộp mọi T) ---
    cap = d.groupby(["ma", "base_unit"]).apply(lambda g: pd.Series({**tom_tat(g, ""), "nhom": g.nhom.iloc[0], "so_moc_T": g["T"].nunique()}), include_groups=False).reset_index().drop(columns="nhom", errors="ignore")
    cap["nhom"] = cap.ma.map(nhom).fillna("Vật tư"); cap.to_csv(OUT / "viec5_theo_cap.csv", index=False, encoding="utf-8-sig")
    pc = cap[cap.so_dong >= 10]
    ghi["so_cap_co_dong_kiem"] = int(len(cap)); ghi["so_cap_tu_10_dong_kiem"] = int(len(pc))
    ghi["trung_vi_ty_le_trong_theo_cap_tu_10_dong"] = float(pc.trong_p25_p75.median()) if len(pc) else None
    n, x = len(d), int(d.trong.sum()); w = wilson(x, n)
    ghi["tat_ca"] = dict(so_dong=n, trong=x / n, wilson_95=w)
    # khoảng tin cậy bootstrap theo CẶP (dòng cùng cặp tương quan): lấy mẫu lại các cặp
    rng = np.random.default_rng(20261219); grp = [g for _, g in d.groupby(["ma", "base_unit"])]; vals = []
    for _ in range(1000):
        s = [grp[i] for i in rng.integers(0, len(grp), len(grp))]; vals.append(np.mean(np.concatenate([g.trong.values for g in s])))
    ghi["tat_ca"]["bootstrap_cap_95"] = (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5)))
    # --- đường cơ sở (a) giá lần trúng gần nhất: trên mọi cặp (đã có sai_so_last); so sánh trung vị huấn luyện vs lần gần nhất ---
    # --- mặt hàng của từng bộ đề ---
    Tcuoi = MOC_T[-1]
    for spec in a.bo_de:
        path, ten = spec.rsplit(":", 1)
        items = doc_bo_de(path if Path(path).is_absolute() else ROOT / path)
        rows, tong_a = [], []
        for it in items:
            if not it["ma"] or not it["bu"]: rows.append(dict(stt=it["stt"], ten=it["ten"], nhom=it["nhom"], cu_moi=it["cu_moi"], ma=it["ma"] or "", bu=it["bu"] or "", ghi_chu="không có cặp (loại hàng, đơn vị gốc)")); continue
            g = d[(d.ma == it["ma"]) & (d.base_unit == it["bu"])]
            p = pr[(pr.ma == it["ma"]) & (pr.base_unit == it["bu"]) & (pr["T"] == Tcuoi)]
            kw = nfc_lower(it["ten"]).strip()
            r = dict(stt=it["stt"], ten=it["ten"], nhom=it["nhom"], cu_moi=it["cu_moi"], ma=it["ma"], bu=it["bu"], so_dong_kiem=len(g), so_moc_T=int(g["T"].nunique()) if len(g) else 0)
            if len(g):
                r.update(he_thong_trong=float(g.trong.mean()), he_thong_mdape=float(g.sai_so_med.median()), lan_gan_nhat_mdape=float(g.sai_so_last.median()))
                ak = []                                    # cơ sở (b): từ khóa, mỗi mốc T một lần
                for T, gt in g.groupby("T"):
                    n_a, a25, amed, a75 = co_so_tu_khoa(con, kw, T)
                    if n_a >= 3:
                        ak.append(pd.DataFrame(dict(trong=(gt.gia >= a25) & (gt.gia <= a75), err=(amed - gt.gia).abs() / gt.gia)))
                if ak:
                    ak = pd.concat(ak); r.update(tu_khoa_trong=float(ak.trong.mean()), tu_khoa_mdape=float(ak.err.median()), tu_khoa_so_dong=len(ak))
            if len(p) and p.iloc[0].n >= 3:
                q = p.iloc[0]; gb = it["gia_bao"]
                r.update(T_cuoi=str(Tcuoi), gia_bao=gb, p25_Tcuoi=q.p25, med_Tcuoi=q.med, p75_Tcuoi=q.p75, gia_bao_trong_Tcuoi=bool(q.p25 <= gb <= q.p75), nhan_gia_bao_Tcuoi=label(gb, int(q.n), q.p25, q.med, q.p75))
            rows.append(r)
        df = pd.DataFrame(rows); df.to_csv(OUT / f"viec5_mat_hang_{ten}.csv", index=False, encoding="utf-8-sig")
        has = df[df.get("so_dong_kiem", pd.Series(dtype=float)).fillna(0) > 0] if "so_dong_kiem" in df else df.iloc[0:0]
        dd = d.merge(pd.DataFrame([dict(ma=i["ma"], base_unit=i["bu"]) for i in items if i["ma"] and i["bu"]]).drop_duplicates(), on=["ma", "base_unit"])
        ghi[ten] = dict(so_mat_hang_co_cap=int(df.so_dong_kiem.notna().sum()) if "so_dong_kiem" in df else 0, so_mat_hang_co_dong_kiem=int(len(has)), so_dong_kiem_gop=int(len(dd)),
                        he_thong=tom_tat(dd, ten), gia_bao_trong_Tcuoi=(int(df.gia_bao_trong_Tcuoi.sum()), int(df.gia_bao_trong_Tcuoi.notna().sum())) if "gia_bao_trong_Tcuoi" in df else (0, 0))
        if "tu_khoa_trong" in df:
            tk = df[df.tu_khoa_so_dong.notna()]
            ghi[ten]["tu_khoa_gop"] = dict(so_mat_hang=int(len(tk)), trong=float(np.average(tk.tu_khoa_trong, weights=tk.tu_khoa_so_dong)), mdape_trung_vi_cac_mat_hang=float(tk.tu_khoa_mdape.median()),
                                           he_thong_cung_mat_hang_trong=float(np.average(tk.he_thong_trong, weights=tk.so_dong_kiem)), he_thong_mdape_cung_mat_hang=float(tk.he_thong_mdape.median()))
    json.dump(ghi, open(OUT / "viec5_tom_tat.json", "w"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(ghi, ensure_ascii=False, indent=1, default=str)[:3500]); print(pd.DataFrame(ts).round(3).to_string())


if __name__ == "__main__":
    main()

"""Việc 3 (task 19/12): kiểm thử 50 mặt hàng, cách A (từ khóa) và cách B (hệ thống), độ phủ theo hai cách hiểu. CHỈ ĐỌC.
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/danh_gia_1912/viec3_kiem_thu.py --bo-de reports/danh_gia_1912/bo_de_50.xlsx --ten trong_mau
      PYTHONPATH=src .venv-docker/bin/python reports/danh_gia_1912/viec3_kiem_thu.py --bo-de reports/danh_gia_1912/bo_de_50_ngoai_mau.xlsx --ten ngoai_mau
Định nghĩa độ phủ (ghi lại ở REPORT.md): ch1a = % mặt hàng có giá tham khảo ở tầng loại hàng (>= 3 dòng sạch trong cửa sổ 12/24/36 tháng, cùng đơn vị gốc);
 ch1b = % mặt hàng mà trong loại hàng đó có ít nhất một sản phẩm cụ thể đủ >= 3 dòng sạch (cùng cửa sổ của loại hàng); ch2a = % mặt hàng có giá tham khảo ở loại hàng
 HOẶC ở đường theo sản phẩm (ô tìm tên); ch2b = % tổng thành tiền báo giá (giá báo x khối lượng) của các mặt hàng đó."""
import argparse, json, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from dg_eval import *


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--bo-de", required=True); ap.add_argument("--ten", required=True); a = ap.parse_args()
    con = connect(); build_base(con)
    items = doc_bo_de(a.bo_de if Path(a.bo_de).is_absolute() else ROOT / a.bo_de)
    tc = {(r[0], r[1]): r[2:] for r in con.execute("select ma_loai_hang, don_vi_goc, cua_so_thang, so_dong_sach, p25, trung_vi, p75 from tc").fetchall()}
    rows, RA, RB = [], [], []
    for it in items:
        b = evaluate_item(con, it); A = evaluate_item(con, it, Cfg(ten="Cách A", loai_hang=False))
        RB.append(b); RA.append(A)
        # đếm lại cách B bằng đường độc lập (gold.v_tra_cuu_loai_hang đã dựng sẵn trong cache `tc`)
        kt = "không có loại hàng/đơn vị gốc"
        if it["ma"] and it["bu"]:
            t = tc.get((it["ma"], it["bu"]))
            if t is None: kt = "không có cặp trong v_tra_cuu_loai_hang" + (" (khớp: B cũng không có)" if not b["co_gia"] and b["kenh"] != "loại hàng" else " (LỆCH)")
            else: kt = "khớp" if (b["kenh"] == "loại hàng" and (b["cua_so"], b["n"]) == (t[0], t[1]) and all(abs(x - y) <= 1e-6 * max(1, abs(y)) for x, y in zip((b["p25"], b["med"], b["p75"]), t[2:]))) else ("khớp (dưới 3 dòng, đường SP)" if b["kenh"] != "loại hàng" and t[1] < 3 else f"LỆCH: v_tra_cuu {t}")
        gb = it["gia_bao"]
        rows.append({"stt": it["stt"], "stt_vidu": it["stt_vidu"], "nhom": it["nhom"], "cu_moi": it["cu_moi"], "cu_moi_chi_tiet": it["cu_moi_chi_tiet"], "ten": it["ten"], "don_vi": it["don_vi"], "khoi_luong": it["kl"], "gia_bao": gb, "thanh_tien": gb * it["kl"],
                     "A_so_dong_tat_ca": A.get("n_dong_tat_ca"), "A_so_dong_gia_duong": A["n"], "A_khac_don_vi": A.get("khac_don_vi"), "A_p25": A["p25"], "A_trung_vi": A["med"], "A_p75": A["p75"], "A_nhan": A["nhan"],
                     "A_chenh_pct": ((gb / A["med"] - 1) * 100 if A["med"] else None), "A_xuong_san_pham": A["co_sp"],
                     "B_ma_loai_hang": it["ma"] or "", "B_don_vi_goc": it["bu"] or "", "B_kenh": b["kenh"], "B_cua_so_thang": b["cua_so"], "B_so_dong": b["n"], "B_p25": b["p25"], "B_trung_vi": b["med"], "B_p75": b["p75"], "B_nhan": b["nhan"],
                     "B_chenh_pct": ((gb / b["med"] - 1) * 100 if b["med"] else None), "B_co_gia_tang_loai_hang": b["co_gia"], "B_xuong_san_pham": b["co_sp"], "B_dem_lai_v_tra_cuu": kt})
    import pandas as pd
    df = pd.DataFrame(rows); df.to_csv(OUT / f"viec3_{a.ten}.csv", index=False, encoding="utf-8-sig")
    tong = {}
    for ten, sel in (("tat_ca", lambda x: True), *[("nhom:" + g, (lambda x, g=g: x["nhom"] == g)) for g in ("Hóa chất", "Vật tư", "Thiết bị")], *[("cu_moi:" + g, (lambda x, g=g: x["cu_moi"] == g)) for g in sorted({r["cu_moi"] for r in RB})]):
        tong[ten] = {"B": tong_hop([x for x in RB if sel(x)]), "A": tong_hop([x for x in RA if sel(x)])}
    json.dump(dict(bo_de=str(a.bo_de), ten=a.ten, moc=str(MOC), tong_hop=tong), open(OUT / f"viec3_{a.ten}_tong_hop.json", "w"), ensure_ascii=False, indent=1)
    print(df["B_dem_lai_v_tra_cuu"].value_counts().to_dict())
    for k, v in tong.items(): print(k, {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in v["B"].items() if kk.startswith(("so_", "ch", "cung", "p75"))})


if __name__ == "__main__":
    main()

"""Đánh giá từng mặt hàng của bộ đề theo một cấu hình (đầy đủ hoặc tắt một thành phần). CHỈ ĐỌC. Dùng cho Việc 3 (cấu hình đầy đủ) và Việc 4 (ablation).
Cách B (hệ thống) = giá tham khảo theo (loại hàng, đơn vị gốc): dòng sạch price_flag='none', gia_don_vi_goc > 0, cửa sổ 12 tháng tính lùi từ ngày mốc 11/12/2026, dưới 3 dòng thì 24 rồi 36.
Cách A = tìm từ khóa (tên mặt hàng, NFC chữ thường) trong tên gốc, 12 tháng, đơn giá > 0, mọi đơn vị, mọi cờ (như kiem_thu_20.py).
Đường theo sản phẩm (SP) = ô tìm theo tên hiển thị sản phẩm, 36 tháng mở rộng 12/24/36, cùng đơn vị gốc, dòng sạch (như kiem_thu_20.py; chỉ dùng khi cách B không trả lời được)."""
from dataclasses import dataclass
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from dg_core import *

LABELS = ("Trong khoảng P25–P75", "Ngoài khoảng P25–P75", "Nghi sai số/đơn vị (≥ 10× hoặc ≤ 0,1× trung vị)", "Dưới 3 kết quả")


def label(gia, n, p25, med, p75):
    if gia is None or n is None or n < 3 or med is None: return LABELS[3]
    if med > 0 and (gia / med >= 10 or gia / med <= 0.1): return LABELS[2]
    return LABELS[0] if p25 <= gia <= p75 else LABELS[1]


@dataclass(frozen=True)
class Cfg:
    ten: str = "Hệ thống đầy đủ"
    unit_norm: bool = True       # False: dùng đơn vị thô (unit_raw chữ thường) thay cho đơn vị gốc, giá theo đơn vị thô (don_gia)
    loai_hang: bool = True       # False: quay về cách A (từ khóa)
    flags: bool = True           # False: không loại dòng bị cờ price_outlier / suspected_total (dòng no_group, not_evaluated vẫn không có cờ sạch)
    expand: bool = True          # False: chỉ cửa sổ 12 tháng
    v7: bool = True              # False: giữ sản phẩm bị luật lệch giá v7 loại trong loại hàng
    raw_key: bool = False        # True: khóa thô (tên gốc|hãng|model|đơn vị) thay cho product_key và tên hiển thị cho đường SP


def _flag_ok(cfg): return "price_flag in ('none','price_outlier','suspected_total')" if not cfg.flags else "price_flag = 'none'"


def evaluate_item(con, it, cfg=Cfg(), moc=MOC):
    """Trả dict kết quả của một mặt hàng ở cấu hình cfg. it: dict từ doc_bo_de (có unit_std)."""
    r = dict(stt=it["stt"], ten=it["ten"], nhom=it["nhom"], cu_moi=it["cu_moi"], gia_bao=it["gia_bao"], thanh_tien=it["gia_bao"] * it["kl"], don_vi=it["don_vi"], ma=it["ma"] or "", bu=it["bu"] or "")
    kw = nfc_lower(it["ten"]).strip()
    r.update(n=0, cua_so=None, p25=None, med=None, p75=None, co_gia=False, co_sp=False, sp_route=False, same_share=None, nhan=LABELS[3], kenh="")
    lo36 = moc - relativedelta(months=36)
    ma_col = "coalesce(ma, ma7)" if not cfg.v7 else "ma"
    if cfg.loai_hang:
        ma, bu = it["ma"], it["bu"]
        if ma and bu:
            if cfg.unit_norm:
                unit_cond, price = "base_unit = ?", "gia"; unit_arg = bu
            else:
                unit_cond, price = "unit_raw_l = ?", "don_gia"; unit_arg = it["don_vi"].strip().lower()
            rows = con.execute(f"""select ngay, {price} g, product_key, rawkey, base_unit from base where {ma_col} = ? and {unit_cond} and {_flag_ok(cfg)} and {price} > 0 and ngay >= ?""", [ma, unit_arg, lo36]).fetchall()
            m, n, p25, med, p75 = window_pick([(x[0], x[1]) for x in rows], moc, expand=cfg.expand)
            lo = moc - relativedelta(months=m)
            used = [x for x in rows if x[0] >= lo]
            key = 3 if cfg.raw_key else 2
            cnt = {}
            for x in used: cnt[x[key]] = cnt.get(x[key], 0) + 1
            r.update(n=n, cua_so=m, p25=p25, med=med, p75=p75, co_gia=n >= 3, co_sp=any(c >= 3 for c in cnt.values()) if n >= 3 else False,
                     same_share=(sum(1 for x in used if x[4] == bu) / len(used)) if used else None, nhan=label(it["gia_bao"], n, p25, med, p75), kenh="loại hàng" if n >= 3 else "")
        if r["n"] < 3 and bu:                              # đường SP (chỉ theo sản phẩm) khi cách B không trả lời được (kể cả mặt hàng không có loại hàng, như kiem_thu_20.py)
            col = "name_l" if cfg.raw_key else "tenhl"
            sp = con.execute(f"""select ngay, gia, product_key, rawkey from base where contains({col}, ?) and price_flag = 'none' and base_unit = ? and gia > 0 and ngay >= ?""", [kw, bu, lo36]).fetchall()
            m2, n2, a, b, c = window_pick([(x[0], x[1]) for x in sp], moc, expand=cfg.expand)
            if n2 >= 3:
                lo2 = moc - relativedelta(months=m2); cnt = {}
                for x in sp:
                    if x[0] >= lo2:
                        k = x[3] if cfg.raw_key else x[2]; cnt[k] = cnt.get(k, 0) + 1
                r.update(sp_route=True, n=n2, cua_so=m2, p25=a, med=b, p75=c, co_sp=any(v >= 3 for v in cnt.values()), nhan=label(it["gia_bao"], n2, a, b, c), kenh="chỉ theo sản phẩm")
        return r
    # cách A (từ khóa)
    lo12 = moc - relativedelta(months=12)
    rows = con.execute("select ngay, don_gia, product_key, base_unit, unit_standard from base where contains(name_l, ?) and ngay >= ?", [kw, lo12]).fetchall()
    pr = [x for x in rows if x[1] is not None and x[1] > 0]
    n, p25, med, p75 = quart([x[1] for x in pr])
    ustd = unit_std(it["don_vi"])
    r.update(n=n, cua_so=12, p25=p25, med=med, p75=p75, co_gia=n >= 3, nhan=label(it["gia_bao"], n, p25, med, p75), kenh="từ khóa",
             same_share=(sum(1 for x in pr if ustd and x[4] == ustd) / len(pr)) if pr else None)
    r["n_dong_tat_ca"] = len(rows); r["khac_don_vi"] = (sum(1 for x in rows if not (ustd and x[4] == ustd)) / len(rows)) if rows else None
    cnt = {}
    for x in pr: cnt[x[2]] = cnt.get(x[2], 0) + 1
    r["co_sp"] = any(c >= 3 for c in cnt.values())
    return r


def tong_hop(res):
    """Chỉ số tổng hợp của một danh sách kết quả mặt hàng."""
    n = len(res)
    if n == 0: return {}
    tien = sum(x["thanh_tien"] for x in res)
    cov = lambda f: sum(1 for x in res if f(x))
    cov_m = lambda f: sum(x["thanh_tien"] for x in res if f(x))
    ratios = [x["p75"] / x["p25"] for x in res if x["co_gia"] and x["p25"]]
    same = [x["same_share"] for x in res if x["same_share"] is not None and x["co_gia"]]
    lab = {l: cov(lambda x, l=l: x["nhan"] == l) for l in LABELS}
    return {"so_mat_hang": n,
            "ch1a_gia_tang_loai_hang": cov(lambda x: x["co_gia"] and x["kenh"] in ("loại hàng", "từ khóa")) / n,
            "ch1b_xuong_tang_san_pham": cov(lambda x: x["co_gia"] and x["co_sp"]) / n,
            "ch2a_mat_hang_co_gia": cov(lambda x: x["co_gia"] or x["sp_route"]) / n,
            "ch2b_ti_le_thanh_tien": cov_m(lambda x: x["co_gia"] or x["sp_route"]) / tien if tien else None,
            "ch2b_chi_tang_loai_hang": cov_m(lambda x: x["co_gia"]) / tien if tien else None,
            "cung_don_vi_tb": float(np.mean(same)) if same else None,
            "p75_p25_trung_vi": float(np.median(ratios)) if ratios else None, "n_ratio": len(ratios),
            **{"nhan:" + l: v for l, v in lab.items()}}

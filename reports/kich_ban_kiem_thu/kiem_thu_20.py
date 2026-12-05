"""Kiểm thử 20 mặt hàng tự động (task 05/12): cách A (tìm từ khóa ngây thơ) so với cách B (hệ thống = logic Power BI). CHỈ ĐỌC.
Nguồn: logs/kt20_cache.duckdb (kt20_cache.py: Gold PostgreSQL + Silver Parquet); cách B lấy trực tiếp từ gold.v_tra_cuu_loai_hang qua kiem_thu_20.sql.
Chạy: PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/kich_ban_kiem_thu/kiem_thu_20.py"""
import csv
import json
import random
import sys
import unicodedata
from pathlib import Path

import duckdb
import numpy as np
import openpyxl
from dateutil.relativedelta import relativedelta
from openpyxl.styles import Font, PatternFill

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "reports" / "powerbi_check"))
from equipment_normalization import units as U  # noqa: E402
from loai_hang import default_catalog  # noqa: E402

OUT = ROOT / "reports" / "kich_ban_kiem_thu"
CACHE = ROOT / "logs" / "kt20_cache.duckdb"
SEED = 20261205
LABELS = ("Trong khoảng P25–P75", "Ngoài khoảng P25–P75", "Nghi sai số/đơn vị (≥ 10× hoặc ≤ 0,1× trung vị)", "Dưới 3 kết quả")
NO_LH = "Không có loại hàng"


def nfc_lower(s):
    return unicodedata.normalize("NFC", s or "").lower()


def no_accent(s):
    s = unicodedata.normalize("NFD", nfc_lower(s)).replace("đ", "d")
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def label(gia, n, p25, med, p75):
    """4 mức như hệ thống: dưới 3 kết quả; ≥ 10× / ≤ 0,1× trung vị; trong P25–P75; ngoài P25–P75."""
    if gia is None or n is None or n < 3 or med is None:
        return LABELS[3]
    if med > 0 and (gia / med >= 10 or gia / med <= 0.1):
        return LABELS[2]
    return LABELS[0] if p25 <= gia <= p75 else LABELS[1]


def pct(gia, med):
    return None if not med or gia is None else (gia / med - 1) * 100


def unit_info(unit):
    """Đơn vị của bộ đề -> (unit_standard, base_unit) bằng chính hàm chuẩn hóa của Silver."""
    f = U.normalize_unit_fields(unit.strip().lower())      # Silver chuẩn hóa đơn vị sau khi đưa về chữ thường
    b = U.base_unit_fields(f["unit_standard"], f["unit_status"], f["package_content_amount"], f["package_content_unit"])
    return f["unit_standard"], b["base_unit"]


def quart(g):
    return (len(g), *(float(np.percentile(g, p)) for p in (25, 50, 75))) if g else (0, None, None, None)


def window_stats(rows_clean, moc):
    """rows_clean: [(ngay, gia)] dòng sạch cùng đơn vị. Cửa sổ 12; dưới 3 dòng thì 24; rồi 36 (cùng luật gold)."""
    for months in (12, 24, 36):
        lo = moc - relativedelta(months=months)
        g = [x for d, x in rows_clean if d >= lo]
        if len(g) >= 3 or months == 36:
            return (months, *quart(g))


def main():
    U.load_rules()
    wb = openpyxl.load_workbook(OUT / "bo_de_20.xlsx", read_only=True)
    rows = list(wb["Bo_de"].iter_rows(values_only=True))
    head, items = rows[0], rows[1:]
    ix = {h: i for i, h in enumerate(head)}
    detail = {r["stt"]: r["chi_tiet"] for r in csv.DictReader(open(ROOT / "reports/loai_hang_v1/vidu_rows.csv", encoding="utf-8-sig"))}
    con = duckdb.connect(str(CACHE), read_only=True)
    con.execute("SET memory_limit='1GB'")
    con.execute("SET threads=1")
    moc = con.execute("select max(ngay) from fact").fetchone()[0]
    lo12 = moc - relativedelta(months=12)
    silver_run = con.execute("select distinct transform_run_id from silver").fetchone()[0]
    print("ngày mốc", moc, "cửa sổ 12 tháng từ", lo12, "Silver run", silver_run)

    # --- ánh xạ mặt hàng -> loại hàng (cơ chế vidu_match: tên trước, không ra thì tên + mô tả) ---
    cat = default_catalog(ROOT)
    lh_gold = {r[0]: r[1] for r in con.execute("select ma_loai_hang, ten_loai_hang from lh where ma_loai_hang is not null").fetchall()}
    mapping = []
    for r in items:
        ten, dv, sv = r[ix["ten_hang"]], r[ix["don_vi"]], str(r[ix["stt_vidu"]])
        res, via = cat.classify(ten), "ten"
        if not res.ma_loai_hang:
            res2 = cat.classify(ten + " " + (detail.get(sv) or "")[:200])
            if res2.ma_loai_hang:
                res, via = res2, "ten+mo_ta"
        std, base = unit_info(dv)
        mapping.append(dict(ma=res.ma_loai_hang, ten_lh=res.ten_loai_hang, via=via if res.ma_loai_hang else "", ly_do=None if res.ma_loai_hang else res.ly_do,
                            unit_std=std, base_unit=base, in_gold=bool(res.ma_loai_hang and res.ma_loai_hang in lh_gold)))

    # --- cách B: SQL trên gold (kiem_thu_20.sql) ---
    values = ",\n  ".join(f"({r[ix['stt']]}, '{m['ma']}', '{m['base_unit']}')" for r, m in zip(items, mapping) if m["ma"] and m["in_gold"] and m["base_unit"])
    sql_b = f"""-- Cách B (kiem_thu_20.sql): giá tham khảo theo (loại hàng, đơn vị gốc) của bộ đề, đọc từ gold.v_tra_cuu_loai_hang (đúng cái Power BI nạp).
-- Ánh xạ mặt hàng -> loại hàng do reports/kich_ban_kiem_thu/kiem_thu_20.py tạo bằng bộ máy loại hàng hiện hành (src/loai_hang.py);
-- đơn vị gốc = chuẩn hóa đơn vị của bộ đề bằng src/equipment_normalization/units.py. Chỉ đọc.
-- Trên Windows: chạy file này bằng psql hoặc dán vào ô truy vấn, so với kiem_thu_20_ketqua_sql.txt (kết quả đã chạy ngày 05/12 trên gold hiện hành).
SELECT m.stt, m.ma_loai_hang, m.don_vi_goc,
       t.cua_so_thang, t.so_dong_sach, t.so_san_pham, t.so_don_vi_mua, t.p25, t.trung_vi, t.p75, t.du_lieu_du, t.don_vi_dong_goi, t.khoang_gia_chua_dong_nhat, t.ngay_moc_du_lieu
FROM (VALUES
  {values}
) AS m(stt, ma_loai_hang, don_vi_goc)
LEFT JOIN gold.v_tra_cuu_loai_hang t ON t.ma_loai_hang = m.ma_loai_hang AND t.don_vi_goc = m.don_vi_goc
ORDER BY m.stt;
"""
    (OUT / "kiem_thu_20.sql").write_text(sql_b, encoding="utf-8")
    import pgq
    cols, got = pgq.q(sql_b)
    (OUT / "kiem_thu_20_ketqua_sql.txt").write_text(" | ".join(cols) + "\n" + "\n".join(" | ".join(str(x) for x in r) for r in got) + "\n", encoding="utf-8")
    B = {r[0]: dict(zip(cols, r)) for r in got}
    avail = {}
    for ma, dv, n in con.execute("select ma_loai_hang, don_vi_goc, so_dong_sach from tc").fetchall():
        avail.setdefault(ma, []).append((dv, n))

    out, sample_rows = [], []
    for r, m in zip(items, mapping):
        stt, ten, dv = r[ix["stt"]], r[ix["ten_hang"]], r[ix["don_vi"]]
        gia_bao = float(r[ix["gia_bao_don_gia_vnd"]])
        kw, kw2 = nfc_lower(ten), no_accent(ten)
        res = {}
        for tag, col, k in (("A", "lower(nfc_normalize(s.name_raw))", kw), ("A2", "replace(strip_accents(lower(nfc_normalize(s.name_raw))), 'đ', 'd')", kw2)):
            res[tag] = con.execute(f"""select f.fact_id, f.ngay, f.don_gia, f.price_flag, lower(trim(s.unit_raw)), s.unit_standard, p.ma_loai_hang
                from fact f join silver s using (source_id) join sp p on p.product_key = f.product_key
                where f.ngay >= ? and contains({col}, ?)""", [lo12, k]).fetchall()
        A, A2 = res["A"], res["A2"]
        pr = lambda q: [x[2] for x in q if x[2] is not None and x[2] > 0]
        na, a25, amed, a75 = quart(pr(A))
        na2, c25, cmed, c75 = quart(pr(A2))
        same = lambda x: m["unit_std"] is not None and x[5] == m["unit_std"]
        row = {
            "STT": stt, "Nhóm": r[ix["nhom"]], "Tên hàng (bộ đề)": ten, "Đơn vị (bộ đề)": dv, "Khối lượng": r[ix["khoi_luong"]], "Giá báo (đồng/đơn vị)": gia_bao,
            "Từ khóa (chữ thường)": kw,
            "A: số dòng": len(A), "A: số dòng có đơn giá > 0": na, "A: số đơn vị tính khác nhau": len({x[4] for x in A}),
            "A: số dòng khác đơn vị bộ đề (đã chuẩn hóa để đếm)": sum(1 for x in A if not same(x)),
            "A: trong đó đơn vị không chuẩn hóa được": sum(1 for x in A if x[5] is None),
            "A: số dòng hệ thống gắn cờ giá (price_outlier, suspected_total)": sum(1 for x in A if x[3] in ("price_outlier", "suspected_total")),
            "A: số dòng không sạch (price_flag khác none)": sum(1 for x in A if x[3] != "none"),
            "A: số dòng thuộc loại hàng khác": (sum(1 for x in A if x[6] and x[6] != m["ma"]) if m["ma"] else None),
            "A: số dòng chưa có loại hàng": sum(1 for x in A if not x[6]),
            "A: P25": a25, "A: trung vị": amed, "A: P75": a75,
            "A bỏ dấu: số dòng": len(A2), "A bỏ dấu: P25": c25, "A bỏ dấu: trung vị": cmed, "A bỏ dấu: P75": c75,
        }
        row["A: nhãn đối chiếu"] = label(gia_bao, na, a25, amed, a75)
        row["A: chênh % giá báo so với trung vị"] = pct(gia_bao, amed)
        row["A bỏ dấu: nhãn đối chiếu"] = label(gia_bao, na2, c25, cmed, c75)
        # --- cách B ---
        b = B.get(stt)
        row.update({"B: mã loại hàng": m["ma"] or NO_LH, "B: tên loại hàng": m["ten_lh"] or "", "B: khớp qua": m["via"], "B: đơn vị gốc dùng": m["base_unit"] or ""})
        ghi = ""
        if not m["ma"]:
            ghi = f"{NO_LH} (bộ máy: {m['ly_do']})"
        elif not m["in_gold"]:
            ghi = f"Loại hàng {m['ma']} khớp theo bộ máy hiện hành nhưng chưa có sản phẩm nào trong Gold hiện hành"
        elif not m["base_unit"]:
            ghi = "Không chuẩn hóa được đơn vị của bộ đề"
        elif b is None or b["so_dong_sach"] is None:
            av = ", ".join(f"{d} ({n})" for d, n in sorted(avail.get(m["ma"], []), key=lambda t: -t[1]))
            if av:
                ghi = f"Loại hàng chưa có dòng sạch theo đơn vị gốc '{m['base_unit']}'; đơn vị có dữ liệu: {av}"
            else:
                fl = con.execute("select f.price_flag, count(*) from fact f join sp p using (product_key) where p.ma_loai_hang = ? group by 1 order by 2 desc", [m["ma"]]).fetchall()
                ghi = "Loại hàng có sản phẩm nhưng không có dòng sạch nào (mọi đơn vị): " + ", ".join(f"{k} {n}" for k, n in fl)
        row["B: ghi chú"] = ghi
        if b and b["so_dong_sach"] is not None:
            bn, b25, bmed, b75 = b["so_dong_sach"], float(b["p25"]), float(b["trung_vi"]), float(b["p75"])
            row.update({"B: cửa sổ (tháng)": b["cua_so_thang"], "B: số dòng sạch": bn, "B: số sản phẩm": b["so_san_pham"], "B: số đơn vị mua": b["so_don_vi_mua"],
                        "B: P25": b25, "B: trung vị": bmed, "B: P75": b75, "B: đơn vị gốc là bao bì không rõ quy cách": b["don_vi_dong_goi"],
                        "B: khoảng giá chưa đồng nhất": b["khoang_gia_chua_dong_nhat"]})
            row["B: nhãn đối chiếu"] = label(gia_bao, bn, b25, bmed, b75)
            row["B: chênh % giá báo so với trung vị"] = pct(gia_bao, bmed)
            row["Tỷ số trung vị A / B"] = amed / bmed if amed and bmed else None
            row["Tỷ số trung vị A bỏ dấu / B"] = cmed / bmed if cmed and bmed else None
            row["Nhãn đổi (A so với B)"] = "Đổi" if row["A: nhãn đối chiếu"] != row["B: nhãn đối chiếu"] else "Không đổi"
            lo = moc - relativedelta(months=int(b["cua_so_thang"]))
            cand = con.execute("""select f.fact_id, s.name_raw, s.manufacturer_raw, s.model_raw, s.specification_raw, s.unit_raw, f.don_gia, f.gia, f.ngay, f.ma_tbmt, p.ten_hien_thi
                from fact f join sp p on p.product_key = f.product_key join silver s using (source_id)
                where p.ma_loai_hang = ? and f.base_unit = ? and f.price_flag = 'none' and f.gia > 0 and f.ngay >= ? order by f.fact_id""",
                               [m["ma"], m["base_unit"], lo]).fetchall()
            row["B: đếm lại từ fact"] = "khớp" if len(cand) == bn else f"LỆCH: {len(cand)}"
            gq = quart([c[7] for c in cand])
            row["B: đếm lại P25/trung vị/P75"] = "khớp" if all(abs(x - y) <= 1e-6 * max(1, abs(y)) for x, y in zip(gq[1:], (b25, bmed, b75))) else f"LỆCH: {gq[1:]}"
            for c in sorted(random.Random(f"{SEED}-{stt}").sample(cand, min(5, len(cand)))):
                sample_rows.append({"stt_mat_hang": stt, "ten_hang_bo_de": ten, "ma_loai_hang": m["ma"], "don_vi_goc": m["base_unit"], "fact_id": c[0],
                                    "ten_hang_goc": c[1], "ten_hien_thi": c[10], "hang_san_xuat": c[2], "model": c[3], "quy_cach": (c[4] or "")[:300], "don_vi": c[5],
                                    "don_gia_goc": c[6], "gia_theo_don_vi_goc": c[7], "ngay": c[8], "ma_tbmt": c[9], "dung_hang_tuong_tu": ""})
        else:
            row["B: nhãn đối chiếu"] = NO_LH if not m["ma"] else "Không có dữ liệu theo đơn vị này"
        # --- đường "chỉ theo sản phẩm": ô tìm theo dim_san_pham[ten_hien_thi] (chỉ khi cách B không trả lời được) ---
        if not (b and b["so_dong_sach"] is not None and b["so_dong_sach"] >= 3) and m["base_unit"]:
            sp = con.execute("""select f.ngay, f.gia, p.product_key from fact f join sp p on p.product_key = f.product_key
                where contains(lower(nfc_normalize(p.ten_hien_thi)), ?) and f.price_flag = 'none' and f.base_unit = ? and f.gia > 0 and f.ngay >= ?""",
                             [kw, m["base_unit"], moc - relativedelta(months=36)]).fetchall()
            cs, n_sp, s25, smed, s75 = window_stats([(x[0], x[1]) for x in sp], moc)
            lo = moc - relativedelta(months=cs)
            row.update({"SP: số sản phẩm": len({x[2] for x in sp if x[0] >= lo}), "SP: cửa sổ (tháng)": cs, "SP: số dòng sạch": n_sp, "SP: P25": s25, "SP: trung vị": smed, "SP: P75": s75,
                        "SP: nhãn đối chiếu": label(gia_bao, n_sp, s25, smed, s75)})
        row["Trả lời được"] = ("Theo loại hàng" if b and b["so_dong_sach"] and b["so_dong_sach"] >= 3 else
                               "Chỉ theo sản phẩm" if (row.get("SP: số dòng sạch") or 0) >= 3 else "Không")
        out.append(row)

    cols_all = []
    for r in out:
        for k in r:
            if k not in cols_all:
                cols_all.append(k)
    fmt = lambda v: "" if v is None else (round(v, 2) if isinstance(v, float) else v)
    with open(OUT / "kiem_thu_20_ketqua.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols_all)
        for r in out:
            w.writerow([fmt(r.get(k)) for k in cols_all])
    wb2 = openpyxl.Workbook()
    ws = wb2.active
    ws.title = "Ket_qua"
    ws.append(cols_all)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DDEBF7")
    for r in out:
        ws.append([fmt(r.get(k)) for k in cols_all])
    ws.freeze_panes = "D2"
    wb2.save(OUT / "kiem_thu_20_ketqua.xlsx")
    with open(OUT / "mau_cham_100.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sample_rows[0]))
        w.writeheader()
        w.writerows(sample_rows)
    meta = dict(ngay_moc=str(moc), cua_so_12_thang_tu=str(lo12), silver_run=silver_run, seed=SEED, so_dong_mau=len(sample_rows))
    (OUT / "kiem_thu_20_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(meta)
    for r in out:
        print(r["STT"], r["Tên hàng (bộ đề)"][:24], "| A", r["A: số dòng"], r.get("A: trung vị"), "| B", r["B: mã loại hàng"], r.get("B: số dòng sạch"), r.get("B: trung vị"),
              r.get("B: đếm lại từ fact", ""), r.get("B: đếm lại P25/trung vị/P75", ""), "|", r["Trả lời được"])


if __name__ == "__main__":
    main()

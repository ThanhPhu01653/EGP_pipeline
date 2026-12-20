"""Việc 2 (task 19/12): bộ đề 50 mặt hàng + mẫu ~100 dòng cho hai người chấm độc lập. CHỈ ĐỌC (Gold/Silver qua logs/kt20_cache.duckdb, dựng ngày 13/12 từ đúng Gold 20261213_021701 và Silver 20261213_022504_307584).
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/danh_gia_1912/viec2_mau_cham.py"""
import csv, json, random, sys
from pathlib import Path
import duckdb, openpyxl
from dateutil.relativedelta import relativedelta
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from equipment_normalization import units as U
from loai_hang import default_catalog

OUT = ROOT / "reports" / "danh_gia_1912"
SEED = 20261219            # seed duy nhất của Việc 2 (rút mẫu và xáo thứ tự dòng)
TARGET = 100               # số dòng mẫu mục tiêu
MAX_PER_ITEM = 3
SPEC_MAX = 500             # cắt quy cách ở 500 ký tự để người chấm đọc được (ghi trong hướng dẫn)
EXAMPLE_FACTS = {768139, 756045, 830306, 772265, 788909, 917769}   # dòng dùng làm ví dụ trong huong_dan_cham.md: loại khỏi mẫu
CACHE = ROOT / "logs" / "kt20_cache.duckdb"


def nhom_tho(nhom_hang):
    if nhom_hang == "Hóa chất, sinh phẩm xét nghiệm": return "Hóa chất"
    if nhom_hang in ("Máy, thiết bị y tế", "Linh kiện, phụ kiện máy"): return "Thiết bị"
    return "Vật tư"


def main():
    U.load_rules()
    cat = default_catalog(ROOT)
    detail = {r["stt"]: r for r in csv.DictReader(open(ROOT / "reports/loai_hang_v1/vidu_rows.csv", encoding="utf-8-sig"))}
    cm = {r["stt_vidu"]: r for r in csv.DictReader(open(OUT / "mat_hang_cu_moi.csv", encoding="utf-8-sig"))}
    bd20 = {}
    for r in list(openpyxl.load_workbook(ROOT / "reports/kich_ban_kiem_thu/bo_de_20.xlsx", read_only=True)["Bo_de"].iter_rows(values_only=True))[1:]:
        bd20[str(r[1])] = dict(stt20=r[0], nhom=r[3], gia=r[7])
    kt20 = {r["STT"]: r for r in csv.DictReader(open(ROOT / "reports/kich_ban_kiem_thu/kiem_thu_20_ketqua.csv", encoding="utf-8-sig"))}
    con = duckdb.connect(str(CACHE), read_only=True)
    con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
    moc = con.execute("select max(ngay) from fact").fetchone()[0]
    run = con.execute("select distinct transform_run_id from silver").fetchone()[0]
    assert str(moc) == "2026-12-11" and run == "20261213_022504_307584", (moc, run)
    lh_gold = {r[0] for r in con.execute("select ma_loai_hang from lh where ma_loai_hang is not null").fetchall()}

    items = []
    for stt, d in detail.items():
        ten, dv = d["ten"], d["don_vi"]
        res, via = cat.classify(ten), "ten"                      # cùng cơ chế kiem_thu_20.py: tên trước, không ra thì tên + mô tả
        if not res.ma_loai_hang:
            r2 = cat.classify(ten + " " + (d["chi_tiet"] or "")[:200])
            if r2.ma_loai_hang: res, via = r2, "ten+mo_ta"
        f = U.normalize_unit_fields(dv.strip().lower())
        b = U.base_unit_fields(f["unit_standard"], f["unit_status"], f["package_content_amount"], f["package_content_unit"])
        gia = float(d["don_gia_quy_doi_vnd"]); tt = int(d["thanh_tien_cell"].replace(".", "")); kl = float(d["khoi_luong"])
        cach = "Thành tiền / khối lượng" if abs(tt / kl - gia) <= 1e-9 * max(1, gia) else "Ô đơn giá/thành tiền bị đọc \"x.000\" thành x: nhân 1.000 (CẦN XÁC NHẬN)"
        nh = bd20[stt]["nhom"] if stt in bd20 else None
        nh_tho = ({"Hóa chất sinh hóa": "Hóa chất", "Vật tư tiêu hao": "Vật tư", "Thiết bị": "Thiết bị"}[nh] if nh else
                  (nhom_tho(res.nhom_hang) if res.ma_loai_hang else "Vật tư"))
        items.append(dict(stt=int(stt), stt_vidu=int(stt), ma_ycbg=d["ma_ycbg"], nhom_tho=nh_tho, nguon_nhom="bo_de_20" if nh else ("bộ máy loại hàng" if res.ma_loai_hang else "mặc định Vật tư (không có loại hàng)"),
                          ten=ten, don_vi=dv, khoi_luong=kl, gia_bao=gia, cach_tinh_gia=cach, cu_moi=cm[stt]["cu_moi_nhi_phan"], cu_moi_chi_tiet=cm[stt]["cu_moi"],
                          trong_20="co" if stt in bd20 else "", ma_lh=res.ma_loai_hang or "", ten_lh=res.ten_loai_hang or "", via=via if res.ma_loai_hang else "", ly_do_khong_gan=res.ly_do or "",
                          unit_std=f["unit_standard"], base_unit=b["base_unit"], in_gold=bool(res.ma_loai_hang and res.ma_loai_hang in lh_gold)))
    for it in items:
        if it["trong_20"]:
            assert abs(it["gia_bao"] - float(bd20[str(it["stt_vidu"])]["gia"])) < 1e-6, ("giá lệch bo_de_20", it["stt_vidu"])

    # --- so sánh 20 mặt hàng cũ: gán tự động hiện tại với kiem_thu_20_ketqua.csv (cách B, 13/12) ---
    so_sanh = []
    for it in items:
        if not it["trong_20"]: continue
        k = kt20[str(bd20[str(it["stt_vidu"])]["stt20"])]
        a = (it["ma_lh"] or "Không có loại hàng", it["base_unit"] or "", it["via"])
        b = (k["B: mã loại hàng"], k["B: đơn vị gốc dùng"], k["B: khớp qua"])
        so_sanh.append(dict(stt_bo_de_20=bd20[str(it["stt_vidu"])]["stt20"], stt_vidu=it["stt_vidu"], ten=it["ten"], ma_moi=a[0], ma_kiem_thu_20=b[0], don_vi_goc_moi=a[1], don_vi_goc_kiem_thu_20=b[1],
                            khop_qua_moi=a[2], khop_qua_kiem_thu_20=b[2], ket_luan="giống" if a == b else "KHÁC"))
    with open(OUT / "so_sanh_20_gan_tu_dong.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, list(so_sanh[0])); w.writeheader(); w.writerows(so_sanh)
    n_khac = sum(1 for r in so_sanh if r["ket_luan"] == "KHÁC")

    # --- bể ứng viên (cách B): cùng điều kiện kiem_thu_20.py (loại hàng + đơn vị gốc, price_flag none, gia > 0, cửa sổ của hệ thống) ---
    tc = {(r[0], r[1]): r[2:] for r in con.execute("select ma_loai_hang, don_vi_goc, cua_so_thang, so_dong_sach from tc").fetchall()}
    seen_text = {}
    for it in items:
        key = (it["ten"].strip().lower(), it["don_vi"].strip().lower())
        first = seen_text.setdefault(key, it["stt_vidu"])
        it["trung_voi"] = first if first != it["stt_vidu"] else ""
        it["pool"] = []
        t = tc.get((it["ma_lh"], it["base_unit"])) if it["in_gold"] and it["base_unit"] else None
        if not t or t[1] is None: it["ly_do_khong_mau"] = "không có kết quả cách B (không loại hàng / không dòng sạch theo đơn vị gốc)"; continue
        if it["trung_voi"]: it["ly_do_khong_mau"] = f"trùng tên + đơn vị với mặt hàng {it['trung_voi']}: dùng chung mẫu của dòng đó"; continue
        lo = moc - relativedelta(months=int(t[0]))
        pool = con.execute("""select f.fact_id, f.source_id, s.name_raw, s.manufacturer_raw, s.model_raw, s.specification_raw, s.unit_raw
            from fact f join sp p on p.product_key = f.product_key join silver s using (source_id)
            where p.ma_loai_hang = ? and f.base_unit = ? and f.price_flag = 'none' and f.gia > 0 and f.ngay >= ? order by f.fact_id""", [it["ma_lh"], it["base_unit"], lo]).fetchall()
        assert len(pool) == t[1], (it["stt_vidu"], len(pool), t)           # đếm lại bằng đường độc lập: khớp số dòng sạch của gold.v_tra_cuu_loai_hang
        it["cua_so"] = int(t[0]); it["n_pool"] = len(pool)
        it["pool"] = [r for r in pool if r[0] not in EXAMPLE_FACTS]
        it["ly_do_khong_mau"] = ""

    # --- chia chỉ tiêu: 2 dòng/mặt hàng trước (hoặc hết nếu ít), phần còn lại (đến TARGET) rải thêm dòng thứ 3 theo seed, mỗi tầng (nhóm × cũ/mới) tỷ lệ theo số mặt hàng ---
    rng = random.Random(SEED)
    act = [it for it in items if it["pool"]]
    quota = {it["stt_vidu"]: min(2, len(it["pool"])) for it in act}
    extra = TARGET - sum(quota.values())
    cand = [it for it in act if len(it["pool"]) > 2]
    strata = {}
    for it in cand: strata.setdefault((it["nhom_tho"], it["cu_moi"]), []).append(it)
    for v in strata.values(): rng.shuffle(v)
    order = sorted(strata)
    while extra > 0 and any(strata.values()):
        for k in order:                                   # vòng tròn qua các tầng: mỗi tầng nhận lần lượt một dòng thứ 3
            if strata[k] and extra > 0:
                it = strata[k].pop(); quota[it["stt_vidu"]] = min(MAX_PER_ITEM, len(it["pool"])); extra -= 1
    chon, dung = [], set()
    for it in act:
        pool = it["pool"][:]; random.Random(f"{SEED}-{it['stt_vidu']}").shuffle(pool)
        k = 0
        for r in pool:
            if k >= quota[it["stt_vidu"]]: break
            if r[0] in dung: continue                      # một fact_id chỉ xuất hiện một lần trong mẫu
            dung.add(r[0]); chon.append((it, r)); k += 1
        it["so_dong_chon"] = k
    rng.shuffle(chon)                                      # thứ tự ngẫu nhiên; mã dòng gán sau khi xáo nên không lộ mặt hàng
    keys = []
    for i, (it, r) in enumerate(chon, 1):
        keys.append(dict(ma_dong=f"D{i:03d}", stt_vidu=it["stt_vidu"], ten_mat_hang=it["ten"], don_vi_mat_hang=it["don_vi"], nhom_tho=it["nhom_tho"], cu_moi=it["cu_moi"], cu_moi_chi_tiet=it["cu_moi_chi_tiet"],
                         ma_loai_hang=it["ma_lh"], fact_id=r[0], source_id=r[1]))
    with open(OUT / "khoa_mau.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, list(keys[0])); w.writeheader(); w.writerows(keys)

    # --- tệp cho người chấm: chỉ mã dòng + chữ gốc; không giá, không loại hàng, không nhãn ---
    heads = ["Mã dòng", "Mặt hàng bệnh viện cần mua: Tên", "Mặt hàng bệnh viện cần mua: Đơn vị", "Dòng trúng thầu: Tên gốc", "Dòng trúng thầu: Hãng", "Dòng trúng thầu: Model",
             "Dòng trúng thầu: Quy cách", "Dòng trúng thầu: Đơn vị", "NHÃN (đúng / không / chưa rõ)", "Ghi chú"]
    for who in (1, 2):
        wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Cham"
        ws.append(heads)
        for c in ws[1]:
            c.font = Font(bold=True); c.alignment = Alignment(wrap_text=True, vertical="top")
            c.fill = PatternFill("solid", fgColor="FFF2CC" if c.column >= 9 else "DDEBF7")
        for k, (it, r) in zip(keys, chon):
            sp = (r[5] or "").replace("\r", " ").replace("\n", " ").strip()
            ws.append([k["ma_dong"], it["ten"], it["don_vi"], r[2], r[3], r[4], sp[:SPEC_MAX] + ("…" if len(sp) > SPEC_MAX else ""), r[6], None, None])
        for col, wd in zip("ABCDEFGHIJ", (9, 34, 12, 44, 24, 18, 70, 10, 18, 40)): ws.column_dimensions[col].width = wd
        for row in ws.iter_rows(min_row=2):
            for c in row: c.alignment = Alignment(wrap_text=True, vertical="top")
        dv = DataValidation(type="list", formula1='"đúng,không,chưa rõ"', allow_blank=True); ws.add_data_validation(dv); dv.add(f"I2:I{len(keys) + 1}")
        ws.freeze_panes = "B2"
        wb.save(OUT / f"mau_cham_doc_lap_nguoi_{who}.xlsx")

    # --- bộ đề 50 ---
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Bo_de_50"
    hd = ["stt", "stt_vidu", "ma_ycbg", "nhom_hang_tho", "nguon_nhom", "ten_hang", "don_vi", "khoi_luong", "gia_bao_don_gia_vnd", "cach_tinh_gia", "cu_moi", "cu_moi_chi_tiet", "trong_bo_de_20",
          "ma_loai_hang_tu_dong", "ten_loai_hang_tu_dong", "khop_qua", "ly_do_khong_gan", "don_vi_goc", "co_ket_qua_cach_B", "so_dong_mau", "ghi_chu_mau"]
    ws.append(hd)
    for c in ws[1]: c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="DDEBF7")
    for it in items:
        ws.append([it["stt"], it["stt_vidu"], it["ma_ycbg"], it["nhom_tho"], it["nguon_nhom"], it["ten"], it["don_vi"], it["khoi_luong"], it["gia_bao"], it["cach_tinh_gia"], it["cu_moi"], it["cu_moi_chi_tiet"], it["trong_20"],
                   it["ma_lh"], it["ten_lh"], it["via"], it["ly_do_khong_gan"], it["base_unit"] or "", "co" if it["pool"] or it.get("n_pool") else "", it.get("so_dong_chon", 0), it["ly_do_khong_mau"]])
    ws.freeze_panes = "G2"
    w2 = wb.create_sheet("Huong_dan")
    for t in ("Bộ đề 50 mặt hàng = 50 dòng `reports/loai_hang_v1/input/vidu.xlsx` (yêu cầu báo giá thật). Giá báo = thành tiền / khối lượng (đã xử lý lỗi Excel đọc \"x.000\" thành x), cùng quy tắc `bo_de_20.xlsx`.",
              "Loại hàng gán TỰ ĐỘNG bằng bộ máy hiện hành (`src/loai_hang.py`), tên trước, không ra thì tên + mô tả; không gán tay.",
              "nhom_hang_tho: 20 mặt hàng cũ lấy theo `bo_de_20.xlsx`; 30 còn lại lấy theo nhóm của loại hàng (bộ máy), mặc định Vật tư khi không có loại hàng. Sơ đồ: Hóa chất, sinh phẩm xét nghiệm → Hóa chất; Máy/thiết bị, linh kiện máy → Thiết bị; còn lại → Vật tư.",
              "cu_moi: cũ = cũ hoặc không xác định ở `kiem_tra_lo_du_lieu.md` (thận trọng); mới = không có dấu vết. cu_moi_chi_tiet giữ ba giá trị."): w2.append([t])
    wb.save(OUT / "bo_de_50.xlsx")

    # --- thống kê để kiểm ---
    from collections import Counter
    st = Counter((k["nhom_tho"], k["cu_moi"]) for k in keys)
    meta = dict(seed=SEED, target=TARGET, max_per_item=MAX_PER_ITEM, ngay_moc=str(moc), silver_run=run, gold_run="20261213_021701", so_dong=len(keys), so_mat_hang_co_mau=len({k["stt_vidu"] for k in keys}),
                tang={f"{a}|{b}": n for (a, b), n in sorted(st.items())}, so_khac_gan_tu_dong_20=n_khac,
                mat_hang_khong_mau={it["stt_vidu"]: it["ly_do_khong_mau"] for it in items if it["ly_do_khong_mau"]},
                dong_moi_mat_hang={it["stt_vidu"]: it.get("so_dong_chon", 0) for it in items if it.get("so_dong_chon")}, loai_khoi_mau_vi_dung_lam_vi_du=sorted(EXAMPLE_FACTS))
    (OUT / "phu_luc" / "viec2_seed_va_thong_ke.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=1)); print("khác gán tự động ở 20 mặt hàng:", n_khac)


if __name__ == "__main__":
    main()

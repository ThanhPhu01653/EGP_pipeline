"""Lập bảng ánh xạ tỉnh cũ -> tỉnh mới: config/reference/tinh_cu_moi.csv (CHỈ ĐỌC Silver run 20261031_222552_210629).

Căn cứ duy nhất: Nghị quyết 202/2025/QH15 (12/06/2025) về sắp xếp đơn vị hành chính cấp tỉnh,
file docs/references/202_2025_QH15_648951.doc. Điều 1 khoản 1–23 ghi từng tỉnh/thành mới và các tỉnh cũ được sáp nhập;
khoản 24 liệt kê 11 tỉnh/thành không sắp xếp. Dữ liệu NQ trong NGHI_QUYET dưới đây gõ tay từ văn bản đó (đã đối chiếu 34 đơn vị).

Cách khớp: so TÊN tỉnh trong nguồn với tên trong nghị quyết, sau khi bỏ tiền tố (Tỉnh/Thành phố/TP.) và bỏ dấu tiếng Việt
(nguồn viết "Đăk Lăk", "Hoà Bình"; nghị quyết viết "Đắk Lắk", "Hòa Bình"). KHÔNG đoán: tên không có trong nghị quyết
để trống ten_tinh_moi và được liệt kê riêng ở reports/gold_prep/tinh_chua_xac_dinh.md, TRỪ các mã có trong DUYET_GHI_DE
(quyết định bằng văn bản của chủ dự án; sửa file CSV bằng tay sẽ mất khi chạy lại, nên mọi quyết định phải nằm ở danh sách đó).
Mã đặc biệt của nguồn (Toàn quốc, Ngoài lãnh thổ Việt Nam) không thuộc nghị quyết: loai riêng.

Chạy: python reports/gold_prep/build_tinh_cu_moi.py   (cần data/silver/equipments; ghi 2 file nói trên)
"""
import csv
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402

import duckdb  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

RUN = "20261031_222552_210629"
ROOT = project_root()
OUT_CSV = ROOT / "config/reference/tinh_cu_moi.csv"
OUT_MD = ROOT / "reports/gold_prep/tinh_chua_xac_dinh.md"
SILVER_GLOB = (ROOT / "data/silver/equipments/**/*.parquet").as_posix()
NQ = "NQ 202/2025/QH15"

# (tên tỉnh/thành mới theo nghị quyết, [các tỉnh/thành cũ được sắp xếp thành nó]) cho Điều 1 khoản 1..23
NGHI_QUYET = {
    1: ("Tỉnh Tuyên Quang", ["Hà Giang", "Tuyên Quang"]),
    2: ("Tỉnh Lào Cai", ["Yên Bái", "Lào Cai"]),
    3: ("Tỉnh Thái Nguyên", ["Bắc Kạn", "Thái Nguyên"]),
    4: ("Tỉnh Phú Thọ", ["Vĩnh Phúc", "Hòa Bình", "Phú Thọ"]),
    5: ("Tỉnh Bắc Ninh", ["Bắc Giang", "Bắc Ninh"]),
    6: ("Tỉnh Hưng Yên", ["Thái Bình", "Hưng Yên"]),
    7: ("Thành phố Hải Phòng", ["Hải Phòng", "Hải Dương"]),
    8: ("Tỉnh Ninh Bình", ["Hà Nam", "Nam Định", "Ninh Bình"]),
    9: ("Tỉnh Quảng Trị", ["Quảng Bình", "Quảng Trị"]),
    10: ("Thành phố Đà Nẵng", ["Đà Nẵng", "Quảng Nam"]),
    11: ("Tỉnh Quảng Ngãi", ["Kon Tum", "Quảng Ngãi"]),
    12: ("Tỉnh Gia Lai", ["Bình Định", "Gia Lai"]),
    13: ("Tỉnh Khánh Hòa", ["Ninh Thuận", "Khánh Hòa"]),
    14: ("Tỉnh Lâm Đồng", ["Đắk Nông", "Bình Thuận", "Lâm Đồng"]),
    15: ("Tỉnh Đắk Lắk", ["Phú Yên", "Đắk Lắk"]),
    16: ("Thành phố Hồ Chí Minh", ["Hồ Chí Minh", "Bà Rịa - Vũng Tàu", "Bình Dương"]),
    17: ("Tỉnh Đồng Nai", ["Bình Phước", "Đồng Nai"]),
    18: ("Tỉnh Tây Ninh", ["Long An", "Tây Ninh"]),
    19: ("Thành phố Cần Thơ", ["Cần Thơ", "Sóc Trăng", "Hậu Giang"]),
    20: ("Tỉnh Vĩnh Long", ["Bến Tre", "Trà Vinh", "Vĩnh Long"]),
    21: ("Tỉnh Đồng Tháp", ["Tiền Giang", "Đồng Tháp"]),
    22: ("Tỉnh Cà Mau", ["Bạc Liêu", "Cà Mau"]),
    23: ("Tỉnh An Giang", ["Kiên Giang", "An Giang"]),
}
# Khoản 24: 11 tỉnh/thành không thực hiện sắp xếp
KHONG_SAP_XEP = [("Tỉnh Cao Bằng", "Cao Bằng"), ("Tỉnh Điện Biên", "Điện Biên"), ("Tỉnh Hà Tĩnh", "Hà Tĩnh"),
                 ("Tỉnh Lai Châu", "Lai Châu"), ("Tỉnh Lạng Sơn", "Lạng Sơn"), ("Tỉnh Nghệ An", "Nghệ An"),
                 ("Tỉnh Quảng Ninh", "Quảng Ninh"), ("Tỉnh Thanh Hóa", "Thanh Hóa"), ("Tỉnh Sơn La", "Sơn La"),
                 ("Thành phố Hà Nội", "Hà Nội"), ("Thành phố Huế", "Huế")]


def fold(name):
    """Bỏ tiền tố hành chính, bỏ dấu, hạ chữ thường: 'Tỉnh Đăk Lăk' -> 'dak lak'."""
    s = re.sub(r"^\s*(tỉnh|thành phố|tp\.?)\s+", "", name.strip().casefold())
    s = unicodedata.normalize("NFD", s.replace("đ", "d"))
    return re.sub(r"\s+", " ", "".join(ch for ch in s if unicodedata.category(ch) != "Mn")).strip()


# fold(tên cũ) -> (tên mới, căn cứ)
LOOKUP = {}
for khoan, (moi, cu_list) in NGHI_QUYET.items():
    for cu in cu_list:
        LOOKUP[fold(cu)] = (moi, f"{NQ} Điều 1 khoản {khoan}: {' + '.join(cu_list)} -> {moi}")
for moi, cu in KHONG_SAP_XEP:
    LOOKUP[fold(cu)] = (moi, f"{NQ} Điều 1 khoản 24: {moi} không thực hiện sắp xếp")
assert len({v[0] for v in LOOKUP.values()}) == 34, "nghị quyết phải cho đúng 34 đơn vị cấp tỉnh"

# Ghi đè có duyệt: (mã nguồn, tên tỉnh mới, căn cứ, ngày duyệt). Tên tỉnh mới PHẢI trùng đúng chuỗi ten_tinh_moi của dòng
# nguồn đã ánh xạ bằng nghị quyết (assert trong main), nên không tạo thêm tỉnh mới ngoài 34 đơn vị.
DUYET_GHI_DE = [
    ("411", "Thành phố Huế",
     "Nghị quyết 175/2024/QH15 thành lập thành phố Huế trực thuộc trung ương trên cơ sở toàn bộ tỉnh Thừa Thiên Huế, hiệu lực 01/01/2025 "
     "(văn bản chưa có trong docs/references; mã 411 = tỉnh Thừa Thiên Huế cũ ghép cùng tỉnh mới với mã 46)",
     "2026-11-09"),
]

SPECIAL = {"toan quoc": ("Toàn quốc", "toan_quoc"), "ngoai lanh tho viet nam": ("Ngoài lãnh thổ Việt Nam", "ngoai_lanh_tho")}


def main():
    con = duckdb.connect()
    con.execute(f"create view s as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
    assert con.execute("select list(distinct transform_run_id) from s").fetchone()[0] == [RUN]
    rows = con.execute(
        """select x.provCode, x.provName, count(distinct source_id) n from (
             select source_id, unnest(from_json(locations_raw, '[{"provCode":"VARCHAR","provName":"VARCHAR"}]')) x
             from s where locations_raw is not null and json_valid(locations_raw)) group by 1, 2 order by 1, 2""").fetchall()
    out, unresolved = [], []
    for code, name, n in rows:
        he = "3 chữ số" if len(code) == 3 else "2 chữ số" if len(code) == 2 else f"{len(code)} chữ số"
        key = fold(name)
        if key in SPECIAL:
            moi, loai = SPECIAL[key]
            out.append([code, name, he, moi, loai, f"Giá trị đặc biệt của nguồn, không thuộc {NQ}", n])
        elif key in LOOKUP:
            moi, can_cu = LOOKUP[key]
            # Tên nguồn khác loại đơn vị với nghị quyết (vd "Thành phố Đồng Nai" trong khi NQ ghi "tỉnh Đồng Nai"):
            # vẫn ghép theo tên đã bỏ tiền tố; chủ dự án soát các dòng này.
            src_city = bool(re.match(r"^\s*(thành phố|tp\.?)\s", name.casefold()))
            if len(code) == 2 and src_city != moi.startswith("Thành phố"):   # mã 2 chữ số đã là hệ mới nên tên phải cùng loại với NQ
                can_cu += f" [LƯU Ý: nguồn ghi '{name}', loại đơn vị khác nghị quyết; ghép theo tên bỏ tiền tố]"
            out.append([code, name, he, moi, "tinh", can_cu, n])
        else:
            out.append([code, name, he, "", "", "", n])
            unresolved.append((code, name, n))
    # Áp danh sách ghi đè có duyệt cho các dòng còn trống (chỉ dòng trống; không đè kết quả của nghị quyết)
    known_new = {r[3] for r in out if r[3]}
    for ma, ten_moi, can_cu, ngay in DUYET_GHI_DE:
        assert ten_moi in known_new, f"ghi đè {ma}: '{ten_moi}' không phải tỉnh mới đã ánh xạ bằng nghị quyết"
        for r in out:
            if r[0] == ma and not r[3]:
                r[3], r[4], r[5] = ten_moi, "tinh", f"{can_cu}; chủ dự án duyệt {ngay}"
        unresolved = [u for u in unresolved if u[0] != ma]
    # Bảng này ghép theo mã; cùng một mã phải ra cùng một tỉnh mới
    by_code = {}
    for r in out:
        by_code.setdefault(r[0], set()).add(r[3])
    conflicts = {c: v for c, v in by_code.items() if len(v) > 1}
    assert not conflicts, f"mã nguồn ứng với nhiều tỉnh mới: {conflicts}"

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ma_nguon", "ten_nguon", "he_ma", "ten_tinh_moi", "loai", "can_cu", "so_dong"])
        w.writerows(out)

    new_names = {r[3] for r in out if r[4] == "tinh"}
    md = ["# Tỉnh chưa xác định được tỉnh mới (cần chủ dự án quyết)\n",
          f"Sinh bởi `reports/gold_prep/build_tinh_cu_moi.py` từ Silver run `{RUN}`; căn cứ {NQ} (`docs/references/202_2025_QH15_648951.doc`) và danh sách ghi đè có duyệt `DUYET_GHI_DE` trong script.\n",
          f"Bảng `config/reference/tinh_cu_moi.csv`: {len(out)} cặp (mã, tên) phân biệt; {len(new_names)}/34 tỉnh mới xuất hiện; "
          f"{len(unresolved)} cặp để trống.\n"]
    if unresolved:
        md.append("| ma_nguon | ten_nguon | số dòng | vì sao để trống |\n|---|---|---:|---|")
        for code, name, n in unresolved:
            md.append(f"| {code} | {name} | {n:,} | Tên không có trong {NQ}; nghị quyết chỉ liệt kê \"thành phố Huế\" ở Điều 1 khoản 24 (đơn vị không sắp xếp), "
                      "không nói \"Thừa Thiên Huế\" đổi thành tên đó. Quan hệ này cần văn bản khác (chưa có trong docs/references) |".replace(",", "."))
    md.append("\nTỉnh mới không xuất hiện trong nguồn: " + (", ".join(sorted({v[0] for v in LOOKUP.values()} - new_names)) or "không") + ".")
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"ghi {OUT_CSV} ({len(out)} dòng), {OUT_MD}; để trống: {len(unresolved)}")
    for u in unresolved:
        print("  chưa xác định:", u)


if __name__ == "__main__":
    main()

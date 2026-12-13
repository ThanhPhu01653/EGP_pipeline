"""task_1312_sau_luot_chot.md, Việc 2: so kết quả phân tích mô tả T0–T6 mốc 13/12 (dap_an_tong_quan_ketqua.txt) với mốc 28/11 (ket_qua_2811/) và ghi
reports/tong_quan/so_sanh_moc_1312.md (nối vào REPORT.md thành mục "Kết quả mốc 13/12"). Giá trị ước tính báo thêm trên dòng đã kiểm giá (price_flag = none, quy tắc 05/12).
Chạy: PGHOST=host.docker.internal PYTHONPATH=src:reports/powerbi_check .venv-docker/bin/python reports/tong_quan/so_sanh_moc_1312.py   (chỉ đọc)"""
from pathlib import Path

import pgq

D = Path(__file__).resolve().parent


vn = lambda x, d=0: f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def blocks(path):
    text = path.read_text(encoding="utf-8")
    out = {}
    for b in text.split("## ")[1:]:
        lines = b.splitlines()
        tag = lines[0].split(" ", 1)[0]
        rows = [[c.strip() for c in l.split("|")] for l in lines[1:] if l.strip()]
        out[tag] = (rows[0], rows[1:]) if rows else ([], [])
    return out


old, new = blocks(D / "ket_qua_2811" / "dap_an_tong_quan_ketqua.txt"), blocks(D / "dap_an_tong_quan_ketqua.txt")


def table(cols, rows):
    return ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(r) + " |" for r in rows]


def side(tag, title, pick=None, note=""):
    co, ro = old[tag]
    cn, rn = new[tag]
    if pick:
        ro, rn = [r for r in ro if pick(r)], [r for r in rn if pick(r)]
    return [f"**{title}** ({tag})" + (f". {note}" if note else ""), "", "28/11:", ""] + table(co, ro) + ["", "13/12:", ""] + table(cn, rn) + [""]


def first(tag):
    return dict(zip(*[new[tag][0], new[tag][1][0]])), dict(zip(*[old[tag][0], old[tag][1][0]]))


# giá trị ước tính trên dòng đã kiểm giá
val = pgq.q("""select count(*) filter (where price_flag='none' and gia_tri_uoc_tinh is not null), coalesce(sum(gia_tri_uoc_tinh) filter (where price_flag='none'),0)::double precision/1e9,
               coalesce(sum(gia_tri_uoc_tinh),0)::double precision/1e9, count(*) filter (where price_flag='none')
               from gold.fact_trung_thau""")[1][0]
byyear = pgq.q("""select extract(year from t.ngay)::int, count(*), count(*) filter (where f.price_flag='none'), round((coalesce(sum(f.gia_tri_uoc_tinh) filter (where f.price_flag='none'),0)::double precision/1e9)::numeric, 1)
                  from gold.fact_trung_thau f join gold.dim_thoi_gian t using (date_key) group by 1 order by 1""")[1]
c1n, c1o = first("T1.1")
md = ["## Kết quả mốc 13/12", "",
      f"Chạy lại `chay_dap_an.py` và kiểm độc lập trên Gold lượt 13/12 (ngày mốc {c1n['ngay_moc']}, cửa sổ 36 tháng từ 2023-12-11; 28/11: ngày mốc {c1o['ngay_moc']}). `chay_dap_an.py` cần sửa nhỏ: `dap_an_tong_quan.sql` nay có các khối `@khoi` (chạy bởi `powerbi/tools/kiem_dap_an.py`) không có nhãn `#T`, script bỏ qua các khối này. "
      "Nhóm Phụ lục 01 nay có tên `Nhóm n: ...` thay mã `N0n`, nên các bảng theo nhóm cấp 2 ở dưới ghi tên mới (N03 = Nhóm 3, N09 = Nhóm 9). Kết quả đầy đủ: `dap_an_tong_quan_ketqua.txt`; mốc 28/11 giữ ở `ket_qua_2811/`.", "",
      "**Kiểm độc lập (pandas)**: `kiem_doc_lap.py` (bản 28/11) ghi cứng số mong đợi và tên nhóm N03/N09 nên báo LỆCH ở mốc mới (đây là lệch của script, không phải của dữ liệu). Bản `kiem_doc_lap_1312.py` lấy số mong đợi từ `dap_an_tong_quan_ketqua.txt` và dùng tên nhóm mới: **TẤT CẢ KHỚP** (T6 11.789 / 978 / 3.268 / 880; T4(b) 11.873 sản phẩm, trung vị 1,07; T3 bốn nhóm HHI khớp từng số; T0 top 10 = 88,5%). Kết quả: `kiem_doc_lap_ketqua_1312.txt`.", "",
      "**Giá trị ước tính** (quy tắc 05/12: chỉ cộng trên dòng đã kiểm giá, `price_flag = none`): "
      f"{vn(val[0])} dòng có giá trị trong {vn(val[3])} dòng đã kiểm giá; tổng **{vn(val[1], 1)} tỷ đồng**. Số `gia_tri_uoc_tinh_ty_dong` của T1.1 ({vn(float(c1n['gia_tri_uoc_tinh_ty_dong']), 1)} tỷ) cộng cả dòng `not_evaluated` nên bị một dòng lỗi quy mô chi phối (TBMT IB2300386139, 75,5%): không trích số đó.", "",
      "| Năm | Dòng fact | Dòng đã kiểm giá | Giá trị ước tính trên dòng đã kiểm giá (tỷ đồng) |", "|---|---:|---:|---:|"]
md += [f"| {y} | {vn(n)} | {vn(s)} | {vn(v, 1)} |" for y, n, s, v in byyear]
md += [""]
md += side("T1.1", "Thẻ tổng")
md += side("T2.1", "Cơ cấu theo nhóm cấp 1")
md += side("T0.2", "Tỷ trọng top 10 dòng lớn nhất")
md += side("T3.2", "Số nhóm cấp 2 đủ điều kiện (HHI)")
ren = {"N01": "Nhóm 1", "N02": "Nhóm 2", "N03": "Nhóm 3", "N04": "Nhóm 4", "N05": "Nhóm 5", "N06": "Nhóm 6", "N07": "Nhóm 7", "N08": "Nhóm 8", "N09": "Nhóm 9"}
co, ro = old["T3.1"]
cn, rn = new["T3.1"]
key = lambda g: next((v for k, v in ren.items() if g == k or g.startswith(v + ":")), g)
ho = {key(r[0]): r for r in ro}
hn = {key(r[0]): r for r in rn}
iv, ic = cn.index("hhi_gia_tri"), cn.index("hhi_lan_trung")
md += ["**HHI theo nhóm cấp 2 (36 tháng)** (T3.1; nhóm Phụ lục khớp theo số nhóm)", "", "| Nhóm | Số nhà thầu 28/11 → 13/12 | HHI giá trị 28/11 → 13/12 | HHI lần trúng 28/11 → 13/12 |", "|---|---|---|---|"]
for g in sorted(hn, key=lambda x: (not x.startswith("Nhóm"), x)):
    a, b = ho.get(g), hn[g]
    md.append(f"| {b[0]} | {a[cn.index('so_nha_thau')] if a else '—'} → {b[cn.index('so_nha_thau')]} | {a[iv] if a else '—'} → {b[iv]} | {a[ic] if a else '—'} → {b[ic]} |")
md += [""]
md += side("T4.1", "Độ phân tán giá: số cặp và sản phẩm đủ điều kiện")
md += side("T4.2", "Trung vị P75/P25 theo cặp (loại hàng, đơn vị gốc)", lambda r: r[0] == "TẤT CẢ")
md += side("T4.3", "Trung vị P75/P25 theo sản phẩm", lambda r: r[0] == "TẤT CẢ")
md += side("T5.1", "Chênh giá theo nhóm nước: số cặp")
md += side("T6.1", "Giá theo số lượng mua (Spearman)")
(D / "so_sanh_moc_1312.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))

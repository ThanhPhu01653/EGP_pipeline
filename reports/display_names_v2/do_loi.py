"""Đo kiểu lỗi của tên hãng, model, tên sản phẩm (task tên hiển thị v2). Số giá trị và số dòng fact theo từng kiểu, mỗi kiểu kèm 10 ví dụ nhiều dòng nhất.
  truoc: giá trị HIỆN HÀNH của Gold (bảng làm việc g_hang.ten_hien_thi, g_sp.model_goc [Power BI đang hiện model gốc], g_sp.ten_hien_thi)  -> do_truoc.md
  sau:   giá trị MỚI (n_hang.ten_hien_thi, n_sp.model_hien_thi, n_sp.ten_moi, do tinh_moi.py tính bằng đúng hàm của gold_load) cạnh cột trước -> do_sau.md
Kiểu lỗi (display_clean.error_kinds, cùng hàm dùng cho bất biến của gold_load): dau_dong, nhan, danh_sach, qua_dai, viet_hoa, giu_cho; thêm cho hãng: key_bi_cat (manufacturer_key dài đúng 40 ký tự = giới hạn cắt
của Silver) và ten_con_cut (tên hiển thị chỉ là chuỗi key bị cắt VÀ có cách ghi gốc dài hơn bắt đầu bằng chuỗi đó); cho model: nhieu_ma (cờ model_nhieu_ma) và mo_ta (cờ model_mo_ta, tỷ lệ dòng >= 50%); cho hãng: nhieu_hang (cờ Silver, >= 50% số dòng của key).
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/display_names_v2/do_loi.py truoc|sau"""
import collections
import re
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import display_clean as D   # noqa: E402
from equipment_normalization import identity as ID, identity_fixes as fx   # noqa: E402

WORK = ROOT / "data" / "work_display_0612.duckdb"
OUT = Path(__file__).resolve().parent
NAMES = {"hang": "Hãng (dim_hang.ten_hien_thi)", "model": "Model (Power BI hiện model_goc; mới: model_hien_thi)", "ten": "Tên sản phẩm (dim_san_pham.ten_hien_thi)"}
EXTRA = {"hang": ["key_bi_cat", "ten_con_cut", "nhieu_hang"], "model": ["nhieu_ma", "mo_ta"], "ten": []}
LIMIT_KEY = 40


def load(con, which):
    """{field: [(giá trị trước, giá trị sau|None, số dòng fact, tập kiểu bổ sung của giá trị trước, tập kiểu bổ sung của giá trị sau, mã)]}"""
    flags = {k: (f or 0) / t for k, f, t in con.execute("select manufacturer_key, sum(n) filter (where nhieu_hang), sum(n) from hang_raw group by 1").fetchall()}
    raws = collections.defaultdict(list)
    for key, raw in con.execute("select manufacturer_key, manufacturer_raw from hang_raw where length(manufacturer_key) = 40").fetchall():
        raws[key].append(raw)
    nz = lambda s: re.sub(r"[^0-9a-z]+", "", D.fold(s or ""))
    hang = []
    for key, old, new, n in con.execute("select h.manufacturer_key, h.ten_hien_thi, x.ten_hien_thi, h.n_fact from g_hang h left join n_hang x using (manufacturer_key) where h.manufacturer_key is not null").fetchall():
        def extra(v):
            e = set()
            if len(key) == LIMIT_KEY:
                e.add("key_bi_cat")
            if v and len(key) == LIMIT_KEY and nz(v) == nz(key) and any(nz(r).startswith(nz(key)) and len(nz(r)) > len(nz(key)) for r in raws[key]):
                e.add("ten_con_cut")        # tên hiển thị chỉ là chuỗi key bị cắt, trong khi có cách ghi gốc dài hơn bắt đầu bằng đúng chuỗi đó
            if flags.get(key, 0) >= 0.5:
                e.add("nhieu_hang")
            return e
        hang.append((old, new if which == "sau" else None, n, extra(old), extra(new), key))
    model, ten = [], []
    mo_ta = dict(con.execute("select comparison_key, r_mo_ta from model_flags").fetchall())
    for ck, mg, mh, tg, tn, n in con.execute("select g.comparison_key, g.model_goc, x.model_hien_thi, g.ten_hien_thi, x.ten_moi, g.n_fact from g_sp g left join n_sp x using (comparison_key) where g.product_key <> -1").fetchall():
        codes = fx.split_model_codes(mg) if mg else []
        e_old = ({"nhieu_ma"} if len(codes) >= 2 else set()) | ({"mo_ta"} if (mo_ta.get(ck) or 0) >= 0.5 else set())
        e_new = ({"nhieu_ma"} if len(codes) >= 2 else set()) | ({"mo_ta"} if (mo_ta.get(ck) or 0) >= 0.5 else set())
        model.append((mg, mh if which == "sau" else None, n, e_old, e_new, ck))
        ten.append((tg, tn if which == "sau" else None, n, set(), set(), ck))
    return {"hang": hang, "model": model, "ten": ten}


def kinds_of(field, v, extra, labels, rules, codes=None):
    return D.error_kinds(field, v, labels, rules, codes) | extra if v is not None else set()


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "truoc"
    assert which in ("truoc", "sau")
    con = duckdb.connect(str(WORK), read_only=True)
    con.execute("SET memory_limit='1GB'")
    con.execute("SET threads=1")
    ID.load_rules()
    labels, rules = D.LabelSet.load(), D.load_rules()
    data = load(con, which)
    meta = dict(con.execute("select k, v from meta").fetchall())
    lines = [f"# Tên hiển thị v2: đo {'TRƯỚC' if which == 'truoc' else 'SAU'} (06/12/2026)", "",
             f"Nguồn: Gold hiện hành (lượt tự động 06/12, Silver run `{meta.get('silver_run')}`, dữ liệu đến 05/12/2026), đọc bằng PostgreSQL chỉ đọc vào `data/work_display_0612.duckdb` (`build_work.py`). "
             + ("Giá trị mới tính bằng `tinh_moi.py` (đúng hàm của `gold_load.py`). " if which == "sau" else "") + "Số dòng = số dòng fact (1.037.255 dòng). Kiểu lỗi: `src/display_clean.py::error_kinds`, nhãn ở `config/display_labels.csv`. Mọi nhãn kiểu lỗi là nhận định của máy, chưa ai duyệt.", ""]
    summary = {}
    for field, items in data.items():
        tot_v, tot_r = len(items), sum(i[2] for i in items)
        cnt_b, row_b = collections.Counter(), collections.Counter()
        cnt_a, row_a = collections.Counter(), collections.Counter()
        ex = collections.defaultdict(list)
        any_b = any_a = 0
        any_br = any_ar = 0
        changed = changed_nokind = 0
        changed_rows = 0
        for old, new, n, e_old, e_new, code in items:
            codes_old = fx.split_model_codes(old) if field == "model" and old else None
            kb = kinds_of(field, old, e_old, labels, rules, codes_old)
            for k in kb:
                cnt_b[k] += 1
                row_b[k] += n
                ex[k].append((n, old, new))
            if kb:
                any_b += 1
                any_br += n
            if which == "sau":
                ka = kinds_of(field, new, e_new, labels, rules, None)
                for k in ka:
                    cnt_a[k] += 1
                    row_a[k] += n
                if ka:
                    any_a += 1
                    any_ar += n
                if (old or "") != (new or ""):
                    changed += 1
                    changed_rows += n
                    if not kb:
                        changed_nokind += 1
        summary[field] = {"values": tot_v, "rows": tot_r, "changed": changed, "changed_nokind": changed_nokind, "changed_rows": changed_rows}
        lines += [f"## {NAMES[field]}", "", f"{tot_v:,} giá trị phân biệt, {tot_r:,} dòng fact.".replace(",", "."), ""]
        kinds = list(D.KINDS) + EXTRA[field]
        if which == "truoc":
            lines += ["| Kiểu lỗi | Số giá trị | % giá trị | Số dòng fact | % dòng |", "| --- | --- | --- | --- | --- |"]
            for k in kinds:
                lines.append(f"| {k} | {cnt_b[k]:,} | {100 * cnt_b[k] / max(tot_v, 1):.2f}% | {row_b[k]:,} | {100 * row_b[k] / max(tot_r, 1):.2f}% |".replace(",", "."))
            lines.append(f"| **có ít nhất một kiểu** | {any_b:,} | {100 * any_b / max(tot_v, 1):.2f}% | {any_br:,} | {100 * any_br / max(tot_r, 1):.2f}% |".replace(",", "."))
        else:
            lines += ["| Kiểu lỗi | Giá trị trước | Giá trị sau | Dòng trước | Dòng sau |", "| --- | --- | --- | --- | --- |"]
            for k in kinds:
                lines.append(f"| {k} | {cnt_b[k]:,} | {cnt_a[k]:,} | {row_b[k]:,} | {row_a[k]:,} |".replace(",", "."))
            lines.append(f"| **có ít nhất một kiểu** | {any_b:,} | {any_a:,} | {any_br:,} | {any_ar:,} |".replace(",", "."))
            lines += ["", f"Giá trị đổi tên hiển thị: **{changed:,}** ({100 * changed / max(tot_v, 1):.2f}% giá trị, {changed_rows:,} dòng fact); trong đó **không thuộc kiểu lỗi nào ở bước 0**: **{changed_nokind:,}** ({100 * changed_nokind / max(tot_v, 1):.2f}% giá trị).".replace(",", ".")]
        lines.append("")
        for k in kinds:
            if cnt_b[k]:
                lines += [f"Ví dụ `{k}` (10 giá trị nhiều dòng nhất; trước" + (" → sau" if which == "sau" else "") + "):", ""]
                for n, old, new in sorted(ex[k], key=lambda x: (-x[0], str(x[1])))[:10]:
                    o = (old or "").replace("\r", "").replace("\n", "⏎")
                    o = (o[:140] + "…") if len(o) > 140 else o
                    s = f"- ({n} dòng) `{o}`"
                    if which == "sau":
                        w = (new or "").replace("\r", "").replace("\n", "⏎")
                        s += f" → `{(w[:140] + '…') if len(w) > 140 else w}`"
                    lines.append(s)
                lines.append("")
    (OUT / f"do_{which}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(l for l in lines if l.startswith("|") or l.startswith("##") or l.startswith("Giá trị đổi")))
    print(summary)


if __name__ == "__main__":
    main()

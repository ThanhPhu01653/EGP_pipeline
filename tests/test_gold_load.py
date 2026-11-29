"""Test các hàm thuần của src/gold_load.py (tách nhà thầu, tỉnh, base_key, is_generic_model, đọc bảng ánh xạ tỉnh, tách DDL).

Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python -m unittest tests.test_gold_load -v
(Windows: set PYTHONPATH=src rồi .venv\\Scripts\\python.exe -m unittest tests.test_gold_load -v)
Dữ liệu trong test là TỰ TẠO theo dạng thật của Silver (chuỗi JSON); riêng test cuối đọc config/reference/tinh_cu_moi.csv thật (chỉ đọc).
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import gold_load as g

MAP = {"101": "Thành phố Hà Nội", "01": "Thành phố Hà Nội", "201": "Tỉnh Tuyên Quang", "211": "Tỉnh Tuyên Quang",
       "225": "Tỉnh Quảng Ninh", "411": None}


def locs(*pairs):
    return json.dumps([{"provCode": c, "provName": n, "districtCode": "x", "districtName": "y"} for c, n in pairs], ensure_ascii=False)


class SplitSupplierTests(unittest.TestCase):
    def test_single_code_and_name(self):
        self.assertEqual(g.split_supplier('["vn0101438495"]', '["CÔNG TY TNHH A"]'), ("vn0101438495", "CÔNG TY TNHH A", "ok"))

    def test_strips_whitespace_keeps_case(self):
        self.assertEqual(g.split_supplier('[" vn01 "]', '[" Liên danh X\\n"]'), ("vn01", "Liên danh X", "ok"))

    def test_null_or_empty_codes_is_missing(self):
        for raw in (None, "", "[]", "null", "không phải json"):
            self.assertEqual(g.split_supplier(raw, None), (None, None, "missing"), raw)

    def test_two_codes_is_not_guessed(self):
        self.assertEqual(g.split_supplier('["a","b"]', '["A","B"]'), (None, None, "multiple"))

    def test_code_without_single_name(self):
        self.assertEqual(g.split_supplier('["a"]', "[]"), ("a", None, "name_missing"))
        self.assertEqual(g.split_supplier('["a"]', '["A","B"]'), ("a", None, "name_missing"))


class ProvinceTests(unittest.TestCase):
    def test_no_location(self):
        for raw in (None, "[]", "", "hỏng"):
            r = g.province_summary(raw, MAP)
            self.assertEqual((r["first_code"], r["first_new"], r["n_provinces"]), (None, None, 0), raw)

    def test_single_province_old_code(self):
        r = g.province_summary(locs(("101", "Thành phố Hà Nội")), MAP)
        self.assertEqual((r["first_code"], r["first_new"], r["n_provinces"], r["unmapped_codes"]), ("101", "Thành phố Hà Nội", 1, []))

    def test_first_province_is_the_first_element(self):
        r = g.province_summary(locs(("225", "Tỉnh Quảng Ninh"), ("101", "Thành phố Hà Nội")), MAP)
        self.assertEqual((r["first_new"], r["n_provinces"]), ("Tỉnh Quảng Ninh", 2))

    def test_several_districts_of_same_province_are_one_province(self):
        r = g.province_summary(locs(("101", "a"), ("101", "a"), ("101", "a")), MAP)
        self.assertEqual(r["n_provinces"], 1)

    def test_two_old_codes_merged_into_one_new_province_are_one_province(self):
        # 201 Hà Giang và 211 Tuyên Quang cùng thành Tuyên Quang -> không phải "nhiều tỉnh"
        r = g.province_summary(locs(("201", "Hà Giang"), ("211", "Tuyên Quang")), MAP)
        self.assertEqual((r["first_new"], r["n_provinces"]), ("Tỉnh Tuyên Quang", 1))

    def test_old_and_new_code_of_same_province(self):
        self.assertEqual(g.province_summary(locs(("101", "a"), ("01", "b")), MAP)["n_provinces"], 1)

    def test_unmapped_code_is_reported_not_guessed(self):
        r = g.province_summary(locs(("411", "Tỉnh Thừa Thiên Huế"), ("999", "Lạ")), MAP)
        self.assertEqual((r["first_code"], r["first_new"], r["n_provinces"], r["unmapped_codes"]), ("411", None, 2, ["411", "999"]))

    def test_element_without_provcode_is_skipped(self):
        raw = json.dumps([{"provName": "x"}, {"provCode": "101", "provName": "Hà Nội"}])
        self.assertEqual(g.parse_locations(raw), [("101", "Hà Nội")])


class BaseKeyTests(unittest.TestCase):
    def test_full_key(self):
        self.assertEqual(g.base_key("abbott", "xyz123", "test"), "abbott|xyz123|test")

    def test_missing_component_gives_empty(self):
        self.assertIsNone(g.base_key("abbott", "xyz123", None))
        self.assertIsNone(g.base_key("abbott", "xyz123", ""))
        self.assertIsNone(g.base_key(None, "xyz123", "test"))
        self.assertIsNone(g.base_key("abbott", "  ", "test"))


class GenericModelTests(unittest.TestCase):
    def test_threshold_is_three_manufacturers(self):
        self.assertFalse(g.is_generic_model(1))
        self.assertFalse(g.is_generic_model(2))
        self.assertTrue(g.is_generic_model(3))
        self.assertTrue(g.is_generic_model(40))

    def test_none_is_not_generic(self):
        self.assertFalse(g.is_generic_model(None))


class SchemaSqlTests(unittest.TestCase):
    def test_split_before_and_after_marker_ignoring_comments(self):
        text = "-- chú thích; có dấu chấm phẩy\nCREATE TABLE a (x int);\nCREATE TABLE b (y int);\n-- @after_load\n-- chú thích\nCREATE INDEX i ON a (x);\n"
        before, after = g.split_schema_sql(text)
        self.assertEqual(before, ["CREATE TABLE a (x int)", "CREATE TABLE b (y int)"])
        self.assertEqual(after, ["CREATE INDEX i ON a (x)"])

    def test_real_schema_file(self):
        before, after = g.split_schema_sql(g.SCHEMA_SQL.read_text(encoding="utf-8"))
        tables = [s for s in before if s.startswith("CREATE TABLE")]
        self.assertEqual(len(tables), 10)                   # 9 chiều (gồm dim_loai_hang) + fact
        self.assertTrue(all(s.startswith("CREATE INDEX") or s.startswith("ANALYZE") for s in after))
        self.assertEqual(sum(s.startswith("CREATE INDEX") for s in after), 8)   # 8 khóa ngoại của fact


class SilverFileSelectionTests(unittest.TestCase):
    def _make(self, names):
        d = Path(tempfile.mkdtemp())
        for rel in names:
            p = d / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"")
        return d

    def test_chunk_order_is_by_date_not_by_folder_name(self):
        # 'month_10' đứng trước 'month_2' nếu sắp xếp theo đường dẫn; phải sắp theo ngày trong tên file
        d = self._make(["year_2024/month_10/equipments_2024-10-01_2024-10-08.parquet",
                        "year_2024/month_2/equipments_2024-02-09_2024-02-16.parquet",
                        "year_2023/month_12/equipments_2023-12-25_2023-12-31.parquet",
                        "year_2024/month_2/equipments_2024-02-01_2024-02-08.parquet"])
        names = [f.name for f in g.select_silver_files(d)]
        self.assertEqual(names, ["equipments_2023-12-25_2023-12-31.parquet", "equipments_2024-02-01_2024-02-08.parquet",
                                 "equipments_2024-02-09_2024-02-16.parquet", "equipments_2024-10-01_2024-10-08.parquet"])

    def test_sample_is_spread_over_time_and_includes_first_and_latest_chunk(self):
        # 10 chunk giả (tên theo tuần); N=4 phải gồm chunk đầu, chunk gần nhất và trải đều, KHÔNG phải 4 chunk đầu.
        names = [f"year_2024/month_{m}/equipments_2024-{m:02d}-01_2024-{m:02d}-08.parquet" for m in range(1, 11)]
        d = self._make(names)
        got = [f.name for f in g.select_silver_files(d, 4)]
        self.assertEqual(got, ["equipments_2024-01-01_2024-01-08.parquet", "equipments_2024-04-01_2024-04-08.parquet",
                               "equipments_2024-07-01_2024-07-08.parquet", "equipments_2024-10-01_2024-10-08.parquet"])
        self.assertEqual(got, sorted(got))                                 # vẫn theo thứ tự thời gian
        self.assertEqual([f.name for f in g.select_silver_files(d, 1)], ["equipments_2024-10-01_2024-10-08.parquet"])   # N=1: file gần nhất
        self.assertEqual(len(g.select_silver_files(d, 99)), 10)
        self.assertEqual(len(g.select_silver_files(d, 10)), 10)

    def test_spread_indices_properties(self):
        for total in (1, 2, 3, 24, 183):
            for n in range(1, min(total, 30) + 1):
                with self.subTest(total=total, n=n):
                    idx = g.spread_indices(total, n)
                    self.assertEqual(len(idx), n)
                    self.assertEqual(len(set(idx)), n)                      # không trùng
                    self.assertEqual(idx, sorted(idx))
                    self.assertEqual(idx[-1], total - 1)                    # luôn gồm file gần nhất
                    if n >= 2:
                        self.assertEqual(idx[0], 0)                         # gồm cả file đầu
        # --sample 24 trên 183 file: gồm file gần nhất, khoảng cách đều (7 hoặc 8 file)
        idx = g.spread_indices(183, 24)
        self.assertEqual({b - a for a, b in zip(idx, idx[1:])}, {7, 8})
        with self.assertRaises(ValueError):
            g.spread_indices(10, 0)

    def test_sample_must_be_positive(self):
        with self.assertRaises(ValueError):
            g.select_silver_files(self._make(["a/equipments_2023-01-01_2023-01-08.parquet"]), 0)

    def test_unknown_file_names_go_last(self):
        d = self._make(["x/zzz.parquet", "x/equipments_2023-01-01_2023-01-08.parquet"])
        self.assertEqual([f.name for f in g.select_silver_files(d)], ["equipments_2023-01-01_2023-01-08.parquet", "zzz.parquet"])


class SilverInvariantTests(unittest.TestCase):
    """Kiểm tra bất biến Silver (truy vấn gộp, chạy trên toàn Silver kể cả --sample). Dòng TỰ TẠO."""

    COLS = ("source_id", "comparison_key", "manufacturer_key", "model_loose", "unit_compare", "base_unit", "base_factor", "identity_tier")

    @staticmethod
    def row(i, unit="cái", base_unit="cái", factor=1, tier="identified", key="auto", mk="hãng x", ml="m1"):
        ck = f"{mk}|{ml}|{unit}" if key == "auto" else key
        if tier != "identified":
            ck = None if key == "auto" else key
        return (str(i), ck, mk, ml, unit, base_unit, factor, tier)

    def run_checks(self, files_rows):
        import duckdb
        import pyarrow as pa
        import pyarrow.parquet as pq
        con = duckdb.connect()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                paths = []
                for n, rows in enumerate(files_rows):
                    cols = list(zip(*rows)) if rows else [[] for _ in self.COLS]
                    types = [pa.string(), pa.string(), pa.string(), pa.string(), pa.string(), pa.string(), pa.int64(), pa.string()]
                    table = pa.table({c: pa.array(list(v), t) for c, v, t in zip(self.COLS, cols, types)})
                    p = Path(tmp) / f"f{n}.parquet"
                    pq.write_table(table, p)
                    paths.append(p)
                paths_sql = ", ".join(g.sql_literal(p.as_posix()) for p in paths)
                con.execute(f"create view silver_all as select * from read_parquet([{paths_sql}], union_by_name=true)")
                return {c["name"]: c for c in g.silver_invariant_checks(con)}, paths
        finally:
            con.close()

    def test_clean_silver_passes_every_check(self):
        checks, _ = self.run_checks([[self.row(1), self.row(2), self.row(3, tier="unidentified")], [self.row(4, unit="bộ", base_unit="bộ")]])
        self.assertTrue(all(c["ok"] for c in checks.values()), [c for c in checks.values() if not c["ok"]])

    def test_two_base_units_in_one_comparison_key_is_caught_even_across_files(self):
        # Đúng lỗi thật 15/11: bước A đổi unit_compare "ống" -> "cái" nhưng base_unit vẫn là "ống".
        files = [[self.row(1), self.row(2)], [self.row(3, unit="cái", base_unit="ống")]]
        checks, _ = self.run_checks(files)
        main = checks["mỗi comparison_key (identified) có đúng 1 hãng, 1 model_loose, 1 unit_compare, 1 base_unit"]
        self.assertFalse(main["ok"])
        self.assertEqual(main["value"], 1)
        self.assertEqual(main["examples"], ["hãng x|m1|cái"])
        self.assertEqual(checks["  - số comparison_key có hơn 1 base_unit"]["value"], 1)
        self.assertEqual(checks["  - số comparison_key có hơn 1 unit_compare"]["value"], 0)

    def test_comparison_key_not_equal_to_parts_is_caught(self):
        checks, _ = self.run_checks([[self.row(1), self.row(2, key="hãng x|m1|bộ")]])
        self.assertFalse(checks["comparison_key = hãng|model_loose|unit_compare ở mọi dòng identified"]["ok"])

    def test_non_identified_with_key_and_missing_base_unit_are_caught(self):
        checks, _ = self.run_checks([[self.row(1, tier="pending", key="hãng x|m1|cái")]])
        self.assertFalse(checks["dòng không identified có comparison_key"]["ok"])
        checks, _ = self.run_checks([[self.row(1, base_unit=None)], [self.row(2, factor=0, unit="bộ", base_unit="bộ")]])
        self.assertEqual(checks["dòng identified thiếu base_unit hoặc base_factor <= 0"]["value"], 2)

    def test_duplicate_source_id_across_files_is_caught(self):
        checks, _ = self.run_checks([[self.row(1)], [self.row(1, unit="bộ", base_unit="bộ")]])
        self.assertEqual(checks["source_id không trùng trong toàn bộ Silver (số dòng - số source_id phân biệt)"]["value"], 1)

    def test_main_runs_invariants_on_all_files_not_on_the_sample(self):
        # Không có PostgreSQL trong test: kiểm cấu trúc main(): bất biến chạy với all_files (toàn bộ), trước khi dựng view mẫu.
        import inspect
        src = inspect.getsource(g.main)
        self.assertIn("run_silver_invariants(con, all_files)", src)
        self.assertNotIn("run_silver_invariants(con, files)", src)
        self.assertLess(src.index("run_silver_invariants(con, all_files)"), src.index('make_silver_view(con, "silver", files)'))
        self.assertLess(src.index("run_silver_invariants(con, all_files)"), src.index("build_dimensions(con"))

    def test_run_silver_invariants_stops_with_example_and_runs_on_all_files(self):
        import duckdb
        import pyarrow as pa
        import pyarrow.parquet as pq
        con = duckdb.connect()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                paths = []
                for n, rows in enumerate([[self.row(1)], [self.row(2, unit="cái", base_unit="ống")]]):
                    cols = list(zip(*rows))
                    types = [pa.string()] * 6 + [pa.int64(), pa.string()]
                    pq.write_table(pa.table({c: pa.array(list(v), t) for c, v, t in zip(self.COLS, cols, types)}), Path(tmp) / f"f{n}.parquet")
                    paths.append(Path(tmp) / f"f{n}.parquet")
                # Thêm các cột Gold còn lại để view SILVER_COLUMNS đọc được: dùng run_silver_invariants qua view tự dựng
                orig = g.make_silver_view
                g.make_silver_view = lambda c, name, files: c.execute(
                    f"create or replace view {name} as select * from read_parquet([{', '.join(g.sql_literal(Path(f).as_posix()) for f in files)}], union_by_name=true)")
                try:
                    with self.assertRaises(SystemExit) as ctx, contextlib.redirect_stdout(io.StringIO()):
                        g.run_silver_invariants(con, paths)      # truyền TOÀN BỘ file, không phụ thuộc mẫu
                finally:
                    g.make_silver_view = orig
        finally:
            con.close()
        self.assertIn("hãng x|m1|cái", str(ctx.exception))
        self.assertIn("bất biến", str(ctx.exception))


class Tang3Tests(unittest.TestCase):
    """Tầng 3: cờ giá và view tra cứu giá. Chạy ĐÚNG file sql/gold/02_tang3.sql trên DuckDB (percentile_cont, UPDATE ... FROM, FILTER
    giống PostgreSQL; chỉ đổi MATERIALIZED VIEW thành TABLE vì DuckDB không có view vật chất hóa). Dòng và giá TỰ TẠO."""

    FLAGS = ("none", "price_outlier", "suspected_total", "no_group", "not_evaluated")

    def make_db(self, fact_rows, products=None, groups=None, dates=None):
        """fact_rows: (source_id, product_key, so_luong, don_gia, tier[, group_key, province_key, buyer_key, date_key])."""
        import duckdb
        con = duckdb.connect()
        con.execute("create schema gold_staging")
        con.execute("""create table gold_staging.fact_trung_thau(source_id varchar, date_key int, buyer_key int, product_key int, group_key int,
                       province_key int, so_luong decimal(38,15), don_gia decimal(38,15), identity_tier varchar, price_flag varchar)""")
        con.execute("""create table gold_staging.dim_san_pham(product_key int, comparison_key varchar, manufacturer_key varchar, ten_hang varchar,
                       model_loose varchar, model_goc varchar, unit_compare varchar, ten_thiet_bi varchar, is_generic_model boolean,
                       ten_hien_thi varchar, loai_hang_key int, ma_loai_hang varchar, ti_le_model_nhieu_ma double)""")
        con.execute("create table gold_staging.dim_loai_hang(loai_hang_key int, ma_loai_hang varchar, ten_loai_hang varchar, nhom_hang varchar, it_du_lieu boolean)")
        con.execute("insert into gold_staging.dim_loai_hang values (-1, null, 'Chưa gán loại hàng', null, true), (1, 'LH1', 'Loại hàng 1', 'Nhóm', true)")
        con.execute("create table gold_staging.dim_nhom_hang(group_key int, nhom_cap_1 varchar, nhom_cap_2 varchar)")
        con.execute("create table gold_staging.dim_thoi_gian(date_key int, ngay date)")
        for r in fact_rows:
            sid, pk, qty, price, tier = r[:5]
            gk, prov, buyer, dk = (list(r[5:]) + [1, 1, 1, 20260101][len(r) - 5:])[:4] if len(r) > 5 else (1, 1, 1, 20260101)
            con.execute("insert into gold_staging.fact_trung_thau values (?,?,?,?,?,?,?,?,?,null)", [sid, dk, buyer, pk, gk, prov, qty, price, tier])
        for pk in sorted({r[1] for r in fact_rows}):
            lh = (1, "LH1") if pk == 1 else (-1, None)
            nm = 0.6 if pk == 3 else 0.0                     # sản phẩm 3: 60% dòng model nhiều mã
            con.execute("insert into gold_staging.dim_san_pham values (?,?,?,?,?,?,?,?,?,?,?,?,?)", [pk, f"h|m{pk}|cái", "h", "Hãng H", f"m{pk}", f"M{pk}", "cái", "Thiết Bị", False, "Tên Hiển Thị", lh[0], lh[1], nm])
        con.execute("insert into gold_staging.dim_nhom_hang values (1,'Nhóm A','A1'), (2,'Nhóm B','B1')")
        for dk, d in (dates or [(20260101, "2026-01-01"), (20260301, "2026-03-01")]):
            con.execute("insert into gold_staging.dim_thoi_gian values (?, ?)", [dk, d])
        return con

    def run_tang3(self, con):
        statements, _after = g.split_schema_sql(g.TANG3_SQL.read_text(encoding="utf-8"))
        for st in statements:
            con.execute(st.replace("CREATE MATERIALIZED VIEW", "CREATE TABLE"))
        return {r[0]: r[1] for r in con.execute("select source_id, price_flag from gold_staging.fact_trung_thau").fetchall()}

    def edge_rows(self):
        rows = [(f"b{i}", 1, 1, 100, "identified") for i in range(7)]                  # 7 dòng giá 100 -> trung vị nhóm 1 là 100
        rows += [("hi", 1, 1, 1000, "identified"),                                       # 1000/100 = 10 -> price_outlier (biên)
                 ("lo", 1, 1, 10, "identified"),                                         # 10/100 = 0,1 -> price_outlier (biên)
                 ("ok_hi", 1, 1, 900, "identified"),                                     # 9 -> none
                 ("tot", 1, 5, 500, "identified"),                                       # 500/100/5 = 1 -> suspected_total
                 ("tot_and_out", 1, 10, 1000, "identified"),                             # vừa nghi tổng vừa lệch 10 lần: suspected_total thắng
                 ("qty2", 1, 2, 200, "identified"),                                      # so_luong < 3 -> không nghi tổng; 2 lần trung vị -> none
                 ("qty_null", 1, None, 100, "identified"),
                 ("pending", 1, 1, 100, "pending"),                                      # không identified -> not_evaluated
                 ("price0", 1, 1, 0, "identified"), ("price_null", 1, 1, None, "identified"),
                 ("g2a", 2, 1, 100, "identified"), ("g2b", 2, 1, 5000, "identified"),    # nhóm 2 dòng -> no_group (kể cả giá lệch)
                 ("g3a", 3, 1, 100, "identified"), ("g3b", 3, 1, 100, "identified"), ("g3c", 3, 1, 1000, "identified")]   # đúng 3 dòng: đánh giá được
        return rows

    def test_flags_on_edge_cases(self):
        con = self.make_db(self.edge_rows())
        got = self.run_tang3(con)
        expected = {"hi": "price_outlier", "lo": "price_outlier", "ok_hi": "none", "tot": "suspected_total", "tot_and_out": "suspected_total",
                    "qty2": "none", "qty_null": "none", "pending": "not_evaluated", "price0": "not_evaluated", "price_null": "not_evaluated",
                    "g2a": "no_group", "g2b": "no_group", "g3a": "none", "g3b": "none", "g3c": "price_outlier"}
        for sid, flag in expected.items():
            with self.subTest(source_id=sid):
                self.assertEqual(got[sid], flag)
        self.assertTrue(all(got[f"b{i}"] == "none" for i in range(7)))
        self.assertNotIn(None, got.values())                                              # không còn NULL
        self.assertTrue(set(got.values()) <= set(self.FLAGS))

    def test_sql_matches_python_reference_on_random_data(self):
        import random
        import statistics
        rng = random.Random(20261116)
        rows, info = [], []
        for pk in range(1, 41):
            for i in range(rng.randint(1, 12)):
                price = None if rng.random() < 0.05 else round(rng.uniform(0, 2000), 3) if rng.random() < 0.1 else round(rng.uniform(50, 400), 3)
                qty = rng.choice([None, 1, 2, 3, 4, 10, 25])
                tier = "identified" if rng.random() < 0.9 else "pending"
                rows.append((f"r{pk}_{i}", pk, qty, price, tier))
        con = self.make_db(rows)
        got = self.run_tang3(con)
        groups = {}
        for sid, pk, qty, price, tier in rows:
            if tier == "identified" and price is not None and price > 0:
                groups.setdefault(pk, []).append(price)
        for sid, pk, qty, price, tier in rows:
            grp = groups.get(pk, [])
            want = g.classify_price(tier == "identified", price, qty, statistics.median(grp) if grp else None, len(grp))
            self.assertEqual(got[sid], want, (sid, price, qty, grp))
        self.assertGreater(len({got[r[0]] for r in rows}), 3)                              # dữ liệu thử có nhiều loại cờ

    def test_independent_duckdb_count_equals_sql_flags(self):
        # expected_price_flag_counts (đối chiếu độc lập trong reconcile) phải cho cùng số dòng từng cờ với SQL Tầng 3.
        con = self.make_db(self.edge_rows())
        con.execute("""create table silver as select source_id, case when product_key > 0 then 'h|m' || product_key || '|cái' end comparison_key,
                       so_luong quantity, don_gia unit_price, identity_tier from gold_staging.fact_trung_thau""")
        got = self.run_tang3(con)
        want = {f: sum(1 for v in got.values() if v == f) for f in self.FLAGS}
        self.assertEqual(g.expected_price_flag_counts(con), want)
        self.assertEqual(sum(want.values()), len(got))

    def test_classify_price_reference_boundaries(self):
        cp = g.classify_price
        self.assertEqual(cp(True, 1000, 1, 100.0, 5), "price_outlier")
        self.assertEqual(cp(True, 10, 1, 100.0, 5), "price_outlier")
        self.assertEqual(cp(True, 999, 1, 100.0, 5), "none")
        self.assertEqual(cp(True, 11, 1, 100.0, 5), "none")
        self.assertEqual(cp(True, 500, 5, 100.0, 5), "suspected_total")
        self.assertEqual(cp(True, 500, 2, 100.0, 5), "none")
        self.assertEqual(cp(True, 1000, 10, 100.0, 5), "suspected_total")
        self.assertEqual(cp(True, 100, 1, 100.0, 2), "no_group")
        self.assertEqual(cp(True, 0, 1, 100.0, 5), "not_evaluated")
        self.assertEqual(cp(True, None, 1, None, 0), "not_evaluated")
        self.assertEqual(cp(False, 100, 1, 100.0, 5), "not_evaluated")

    def test_view_v_tra_cuu_gia(self):
        rows = [(f"c{i}", 1, 1, 100 + i, "identified", 1, 10 + i % 2, 100 + i, 20260101) for i in range(5)]      # 5 dòng sạch 100..104; 2 tỉnh; 5 đơn vị mua
        rows += [("out", 1, 1, 100000, "identified", 2, 30, 200, 20260301),                                      # outlier: không vào giá sạch nhưng vào số dòng, tỉnh, ngày
                 ("noprov", 1, 1, 100, "identified", 1, -1, -1, 20260101)]                                       # tỉnh -1 và đơn vị mua -1 không tính
        rows += [("p2a", 2, 1, 50, "identified"), ("p2b", 2, 1, 60, "identified")]                              # nhóm 2 dòng: no_group, 0 dòng sạch
        rows += [("p3a", 3, 1, 70, "identified"), ("p3b", 3, 1, 71, "identified"), ("p3c", 3, 1, 72, "identified")]   # 3 dòng sạch nhưng 60% model nhiều mã
        con = self.make_db(rows)
        self.run_tang3(con)
        v = {r[0]: r for r in con.execute("""select product_key, so_dong_tat_ca, so_dong_sach, trung_vi_sach, p25_sach, p75_sach, gia_min_sach, gia_max_sach,
                                              ngay_gan_nhat, so_tinh, so_don_vi_mua, nhom_cap_1, ten_hang, model_loose, unit_compare, is_generic_model, ten_hang_hoa_dai_dien, model_hien_thi,
                                              ten_hien_thi, ma_loai_hang, ten_loai_hang, du_dieu_kien_so_gia
                                              from gold_staging.v_tra_cuu_gia order by 1""").fetchall()}
        p1 = v[1]
        self.assertEqual((p1[1], p1[2]), (7, 6))                       # 7 dòng, 6 dòng sạch (5 + noprov 100; outlier loại)
        self.assertEqual(float(p1[3]), 101.5)                          # trung vị của 100,100,101,102,103,104
        self.assertEqual((float(p1[6]), float(p1[7])), (100.0, 104.0))
        self.assertLessEqual(p1[4], p1[3])
        self.assertLessEqual(p1[3], p1[5])
        self.assertEqual(str(p1[8]), "2026-03-01")
        self.assertEqual((p1[9], p1[10]), (3, 6))                      # tỉnh 10, 11, 30 (bỏ -1); đơn vị mua 100..104 và 200
        self.assertEqual(p1[11], "Nhóm A")                             # nhóm xuất hiện nhiều nhất
        self.assertEqual((p1[12], p1[13], p1[14], p1[15]), ("Hãng H", "m1", "cái", False))
        self.assertEqual((p1[16], p1[17]), ("thiết bị", "M1"))          # tên đại diện chữ thường; model gốc từ dim
        p2 = v[2]
        self.assertEqual((p2[1], p2[2]), (2, 0))
        self.assertIsNone(p2[3])                                       # không có dòng sạch -> NULL, không phải 0
        self.assertEqual(len(v), 3)                                    # mỗi sản phẩm đúng một dòng
        self.assertEqual(tuple(p1[18:]), ("Tên Hiển Thị", "LH1", "Loại hàng 1", True))   # tên hiển thị, loại hàng; 6 dòng sạch, 0% model nhiều mã
        self.assertEqual(tuple(p2[18:]), ("Tên Hiển Thị", None, "Chưa gán loại hàng", False))   # không gán: -1; 0 dòng sạch
        self.assertEqual((v[3][2], v[3][18 + 3]), (3, False))          # đủ 3 dòng sạch nhưng tỷ lệ model nhiều mã 60% >= 50%: không đủ điều kiện số giá

    def test_schema_allows_exactly_the_five_flags(self):
        ddl = g.SCHEMA_SQL.read_text(encoding="utf-8")
        for flag in g.PRICE_FLAGS:
            self.assertIn(f"'{flag}'", ddl)
        self.assertEqual(set(g.PRICE_FLAGS), set(self.FLAGS))

    def test_tang3_sql_statements_split_cleanly(self):
        statements, after = g.split_schema_sql(g.TANG3_SQL.read_text(encoding="utf-8"))
        self.assertEqual(after, [])
        self.assertEqual(len(statements), 5)
        self.assertTrue(statements[0].startswith("CREATE MATERIALIZED VIEW gold_staging.mv_gia_san_pham"))
        self.assertTrue(any(s.startswith("CREATE VIEW gold_staging.v_tra_cuu_gia") for s in statements))

    def test_apply_tang3_runs_all_statements_and_reports_counts(self):
        class FakePg:
            def __init__(self):
                self.executed = []

            def execute(self, sql):
                self.executed.append(sql)

            def query(self, sql):
                return [("none", 7), ("no_group", 2), ("not_evaluated", 3)]
        pg = FakePg()
        counts = g.apply_tang3(pg)
        self.assertEqual(len(pg.executed), 5)
        self.assertEqual(counts, {"none": 7, "price_outlier": 0, "suspected_total": 0, "no_group": 2, "not_evaluated": 3})
        pg2 = FakePg()
        pg2.query = lambda sql: [("none", 1), ("NULL", 4)]
        self.assertEqual(g.apply_tang3(pg2)["NULL"], 4)                                      # NULL còn sót được báo để reconcile bắt lỗi

    def test_main_runs_tang3_before_reconcile_and_reconcile_checks_flags(self):
        import inspect
        main_src = inspect.getsource(g.main)
        self.assertLess(main_src.index("apply_tang3(pg, timer)"), main_src.index("reconcile(con, pg"))
        self.assertLess(main_src.index("write_to_postgres(con"), main_src.index("apply_tang3(pg, timer)"))
        self.assertLess(main_src.index("reconcile(con, pg"), main_src.index("swap_schemas(con, pg)"))
        rec = inspect.getsource(g.reconcile)
        for text in ("không còn price_flag NULL", "tổng các loại price_flag = số dòng fact", "tính độc lập trong DuckDB"):
            self.assertIn(text, rec)


class LoaiHangSqlTests(unittest.TestCase):
    """sql/gold/03_loai_hang.sql chạy trên DuckDB (MATERIALIZED VIEW -> TABLE). Cửa sổ tính theo NGÀY MỐC DỮ LIỆU (ngày lớn nhất trong fact)."""

    MOC = "2026-11-22"

    def make_db(self, fact_rows):
        """fact_rows: (loai_hang_key, base_unit, gia, tuoi_ngay, price_flag, origin_key[, product_key])."""
        import duckdb
        from datetime import date, timedelta
        con = duckdb.connect()
        con.execute("create schema gold_staging")
        con.execute("""create table gold_staging.fact_trung_thau(fact_id bigint, product_key int, date_key int, buyer_key int, province_key int,
                       manufacturer_id int, origin_key int, base_unit varchar, gia_don_vi_goc decimal(38,15), price_flag varchar)""")
        con.execute("create table gold_staging.dim_san_pham(product_key int, loai_hang_key int)")
        con.execute("create table gold_staging.dim_thoi_gian(date_key int, ngay date)")
        con.execute("create table gold_staging.dim_xuat_xu(origin_key int, nhom_nuoc_sx varchar)")
        con.execute("create table gold_staging.dim_loai_hang(loai_hang_key int, ma_loai_hang varchar, ten_loai_hang varchar, nhom_hang varchar, it_du_lieu boolean)")
        con.execute("insert into gold_staging.dim_xuat_xu values (-1, 'Chưa xác định'), (1, 'Việt Nam'), (2, 'G7')")
        con.execute("insert into gold_staging.dim_loai_hang values (-1, null, 'Chưa gán', null, true), (1, 'LH1', 'Loại 1', 'N', true), (2, 'LH2', 'Loại 2', 'N', true)")
        moc = date.fromisoformat(self.MOC)
        con.execute("insert into gold_staging.dim_san_pham values (1, 1), (2, 2), (3, -1)")
        for i, (lh, unit, gia, age, flag, org, *pk) in enumerate(fact_rows, start=1):
            d = moc - timedelta(days=age)
            con.execute("insert into gold_staging.dim_thoi_gian select ?, ? where not exists (select 1 from gold_staging.dim_thoi_gian where date_key = ?)",
                        [int(d.strftime("%Y%m%d")), d, int(d.strftime("%Y%m%d"))])
            product = pk[0] if pk else {1: 1, 2: 2, -1: 3}[lh]
            con.execute("insert into gold_staging.fact_trung_thau values (?,?,?,?,?,?,?,?,?,?)",
                        [i, product, int(d.strftime("%Y%m%d")), 100 + i, 10 + i % 3, 1000 + i % 2, org, unit, gia, flag])
        return con

    def run_sql(self, con):
        for st in g.loai_hang_statements():
            con.execute(st.replace("CREATE MATERIALIZED VIEW", "CREATE TABLE"))

    def rows(self, con, view="v_tra_cuu_loai_hang"):
        cur = con.execute(f"select * from gold_staging.{view}")
        names = [d[0] for d in cur.description]
        return [dict(zip(names, r)) for r in cur.fetchall()]

    def scenario(self):
        rows = [(1, "ml", 100, 10, "none", 1), (1, "ml", 110, 20, "none", 1),                         # 2 dòng trong 12 tháng (VN)
                (1, "ml", 120, 400, "none", 2), (1, "ml", 130, 500, "none", 2),                       # 2 dòng trong 12-24 tháng (G7)
                (1, "hộp", 1000, 5, "none", 1), (1, "hộp", 2000, 6, "none", 1), (1, "hộp", 3000, 7, "none", 1),   # 3 dòng trong 12 tháng
                (1, "cái", 50, 900, "none", 2),                                                       # 1 dòng, 30 tháng: cửa sổ 36, chưa đủ dữ liệu
                (1, "cái", 60, 1400, "none", 2),                                                      # > 36 tháng: bị loại
                (1, "ml", 99999, 10, "price_outlier", 1), (1, "ml", 90, 10, "none", 1, 3),            # cờ khác 'none'; sản phẩm không gán loại hàng
                (1, None, 70, 10, "none", 1), (1, "ml", None, 10, "none", 1),                         # không có đơn vị gốc / không có giá
                (1, "ml", 5, 0, "price_outlier", 1)]                                                  # dòng mới nhất (ngày mốc) nhưng không sạch
        rows += [(2, "cái", 10 + i, 30 + i, "none", -1) for i in range(10)]                         # LH2: 10 dòng trong 24 tháng, không rõ nước
        return rows

    def test_windows_follow_data_anchor_and_units_are_separate(self):
        con = self.make_db(self.scenario())
        self.run_sql(con)
        v = {(r["ma_loai_hang"], r["don_vi_goc"]): r for r in self.rows(con)}
        ml = v[("LH1", "ml")]
        self.assertEqual((ml["cua_so_thang"], ml["so_dong_sach"], ml["du_lieu_du"]), (24, 4, True))      # 12 tháng chỉ 2 dòng -> 24 tháng
        self.assertAlmostEqual(ml["trung_vi"], 115.0)
        self.assertEqual((ml["gia_min"], ml["gia_max"]), (100.0, 130.0))                                  # không lẫn dòng hộp/cái, cờ khác none, dòng không giá
        hop = v[("LH1", "hộp")]
        self.assertEqual((hop["cua_so_thang"], hop["so_dong_sach"], hop["trung_vi"], hop["du_lieu_du"]), (12, 3, 2000.0, True))
        cai = v[("LH1", "cái")]
        self.assertEqual((cai["cua_so_thang"], cai["so_dong_sach"], cai["du_lieu_du"]), (36, 1, False))   # dòng 40 tháng tuổi bị loại
        self.assertEqual(len(v), 4)                                                                       # LH1 ml/hộp/cái + LH2 cái
        self.assertEqual(str(ml["ngay_moc_du_lieu"]), self.MOC)                                           # mốc = ngày lớn nhất trong fact, không phải hôm nay

    def test_one_row_per_loai_hang_and_unit_pair(self):
        con = self.make_db(self.scenario())
        self.run_sql(con)
        pairs = [(r["ma_loai_hang"], r["don_vi_goc"]) for r in self.rows(con)]
        self.assertEqual(len(pairs), len(set(pairs)))
        self.assertTrue(all(u is not None for _, u in pairs))
        nuoc = [(r["ma_loai_hang"], r["don_vi_goc"], r["nhom_nuoc_sx"]) for r in self.rows(con, "v_gia_theo_nhom_nuoc")]
        self.assertEqual(len(nuoc), len(set(nuoc)))

    def test_price_by_origin_group_uses_own_window(self):
        con = self.make_db(self.scenario())
        self.run_sql(con)
        n = {(r["ma_loai_hang"], r["don_vi_goc"], r["nhom_nuoc_sx"]): r for r in self.rows(con, "v_gia_theo_nhom_nuoc")}
        vn = n[("LH1", "ml", "Việt Nam")]
        self.assertEqual((vn["so_dong_sach"], vn["cua_so_thang"], vn["du_lieu_du"]), (2, 36, False))     # chỉ 2 dòng ở mọi cửa sổ
        g7 = n[("LH1", "ml", "G7")]
        self.assertEqual((g7["so_dong_sach"], g7["cua_so_thang"]), (2, 36))
        self.assertEqual(n[("LH2", "cái", "Chưa xác định")]["so_dong_sach"], 10)                          # không có nước: nhóm riêng, không phải vùng

    def test_it_du_lieu_means_under_10_clean_rows_in_24_months(self):
        con = self.make_db(self.scenario())
        self.run_sql(con)
        flags = dict(con.execute("select ma_loai_hang, it_du_lieu from gold_staging.dim_loai_hang").fetchall())
        self.assertTrue(flags["LH1"])             # 4 (ml) + 3 (hộp) = 7 dòng trong 24 tháng
        self.assertFalse(flags["LH2"])            # 10 dòng
        self.assertEqual(g.LOAI_HANG_SQL.read_text(encoding="utf-8").count("CREATE VIEW"), 2)

    def review_scenario(self):
        rows = [(1, "ml", 1 if i < 5 else 100, 10 + i, "none", 1) for i in range(10)]                    # 10 dòng, P75/P25 = 100: khoảng giá chưa đồng nhất
        rows += [(1, "hộp", 100 + i, 10 + i, "none", 1) for i in range(10)]                               # 10 dòng, tỷ số ~ 1,1: đồng nhất, và 'hộp' là bao bì
        rows += [(2, "chai", 1 if i < 5 else 100, 10 + i, "none", 2) for i in range(10)]                  # vừa chưa đồng nhất vừa là bao bì
        for unit in ("g", "kg", "m", "lít", "ống"):                                                         # thêm cặp đồng nhất để hàng rào Tukey đủ chặt
            rows += [(1, unit, 100 + i, 10 + i, "none", 1) for i in range(10)]
        rows += [(2, "cái", 1 if i < 4 else 100, 10 + i, "none", 2) for i in range(9)]                    # chỉ 9 dòng: chưa đủ để xét
        return rows

    def test_review_queue_and_packaging_flags(self):
        con = self.make_db(self.review_scenario())
        self.run_sql(con)
        v = {(r["ma_loai_hang"], r["don_vi_goc"]): r for r in self.rows(con)}
        flags = {k: (r["khoang_gia_chua_dong_nhat"], r["don_vi_dong_goi"]) for k, r in v.items()}
        self.assertEqual(flags[("LH1", "ml")], (True, False))
        self.assertEqual(flags[("LH1", "hộp")], (False, True))            # bao bì nhưng khoảng giá đồng nhất: chỉ cờ đóng gói
        self.assertEqual(flags[("LH2", "chai")], (True, True))
        self.assertEqual(flags[("LH2", "cái")], (False, False))           # < 10 dòng: không xét khoảng giá
        self.assertTrue(all(isinstance(r["khoang_gia_chua_dong_nhat"], bool) and isinstance(r["don_vi_dong_goi"], bool) for r in v.values()))

    def test_no_pair_has_enough_rows_means_no_flag_not_null(self):
        con = self.make_db(self.scenario()[:8])
        self.run_sql(con)
        self.assertTrue(all(r["khoang_gia_chua_dong_nhat"] is False for r in self.rows(con)))

    def test_threshold_is_at_least_5_even_when_all_pairs_are_uniform(self):
        rows = [(1, "ml", 100 + i, 10 + i, "none", 1) for i in range(10)] + [(2, "ml", 100 + 3 * i, 10 + i, "none", 1) for i in range(10)]
        rows += [(1, "cái", 10 if i < 5 else 40, 10 + i, "none", 1) for i in range(10)]                    # tỷ số 4 < 5: không gắn dù cao hơn các cặp khác
        con = self.make_db(rows)
        self.run_sql(con)
        self.assertTrue(all(not r["khoang_gia_chua_dong_nhat"] for r in self.rows(con)))

    def test_packaging_units_come_from_units_rules_json(self):
        self.assertEqual(g.packaging_units(), ["chai", "lọ", "can", "hộp", "túi", "gói", "bộ", "bình", "thùng"])
        import json
        import tempfile
        d = Path(tempfile.mkdtemp())
        (d / "u.json").write_text(json.dumps({"packaging_pattern": "(?P<package>xô|chậu)\\s+(?P<amount>\\d+)"}), encoding="utf-8")
        self.assertEqual(g.packaging_units(d / "u.json"), ["xô", "chậu"])
        (d / "bad.json").write_text(json.dumps({"packaging_pattern": "abc"}), encoding="utf-8")
        with self.assertRaises(ValueError):
            g.packaging_units(d / "bad.json")
        self.assertNotIn("{{", "\n".join(g.loai_hang_statements()))        # mọi chỗ giữ chỗ đã được thay

    def test_sql_statements_split_cleanly(self):
        statements, after = g.split_schema_sql(g.LOAI_HANG_SQL.read_text(encoding="utf-8"))
        self.assertEqual(after, [])
        self.assertEqual(len(statements), 5)
        self.assertTrue(statements[0].startswith("CREATE MATERIALIZED VIEW gold_staging.mv_dong_sach_loai_hang"))


class OriginRegionTests(unittest.TestCase):
    def test_config_maps_to_five_regions_and_taiwan_hongkong_are_other(self):
        regions = g.load_origin_regions(g.ORIGIN_REGIONS_CSV)
        self.assertEqual(set(regions.values()), {"Việt Nam", "Trung Quốc", "G7", "EU ngoài G7", "Khác"})
        self.assertEqual(regions["đài loan"], "Khác")
        self.assertEqual(regions["hồng kông"], "Khác")
        self.assertEqual(regions["việt nam"], "Việt Nam")
        self.assertNotIn("Chưa xác định", regions.values())          # không có nước là trạng thái, không phải vùng

    def test_conflicting_duplicate_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "r.csv"
            path.write_text("origin_standard,vung_xuat_xu\nmỹ,G7\nmỹ,Khác\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                g.load_origin_regions(path)


class OriginRegionMissingTests(unittest.TestCase):
    REGIONS = {"việt nam": "Việt Nam", "mỹ": "G7"}

    def test_missing_origin_is_grouped_not_fatal(self):
        mapping, missing = g.split_origin_regions([("việt nam", 100), ("mỹ", 50), ("thổ nhĩ kỳ", 7), ("peru", 20)], self.REGIONS)
        self.assertEqual(mapping["việt nam"], "Việt Nam")
        self.assertEqual(mapping["thổ nhĩ kỳ"], g.NO_GROUP_ORIGIN)
        self.assertEqual(g.NO_GROUP_ORIGIN, "Chưa phân nhóm")
        self.assertNotEqual(g.NO_GROUP_ORIGIN, g.NO_ORIGIN_REGION)                           # khác 'Chưa xác định' (dòng không có nước)
        self.assertEqual(missing, [("peru", 20), ("thổ nhĩ kỳ", 7)])                        # sắp theo số dòng giảm dần

    def test_nothing_missing(self):
        mapping, missing = g.split_origin_regions([("việt nam", 1)], self.REGIONS)
        self.assertEqual((mapping, missing), ({"việt nam": "Việt Nam"}, []))

    def test_missing_file_is_written_for_review_and_removed_when_nothing_is_missing(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "gold_load" / "origin_regions_missing.csv"
            self.assertIsNone(g.write_origin_missing(path, []))
            self.assertFalse(path.exists())
            self.assertEqual(g.write_origin_missing(path, [("peru", 20), ("thổ nhĩ kỳ", 7)]), str(path))
            lines = path.read_text(encoding="utf-8-sig").splitlines()
            self.assertEqual(lines[0], "origin_standard,so_dong_silver,nhom_tam_thoi,vung_xuat_xu_de_xuat")
            self.assertEqual(lines[1], "peru,20,Chưa phân nhóm,")                              # cột vùng đề xuất để trống: không đoán
            g.write_origin_missing(path, [])
            self.assertFalse(path.exists())

    def test_every_real_silver_country_would_map_to_one_of_five_regions_or_the_missing_group(self):
        regions = g.load_origin_regions(g.ORIGIN_REGIONS_CSV)
        mapping, missing = g.split_origin_regions([(o, 1) for o in list(regions) + ["nước chưa có"]], regions)
        self.assertEqual(missing, [("nước chưa có", 1)])
        self.assertEqual(set(mapping.values()) - {g.NO_GROUP_ORIGIN}, {"Việt Nam", "Trung Quốc", "G7", "EU ngoài G7", "Khác"})


class ResourceSettingTests(unittest.TestCase):
    def test_memory_limit_accepts_duckdb_sizes(self):
        for ok in ("3GB", "2048MB", "1.5GiB", " 4 gb "):
            self.assertEqual(g.valid_memory_limit(ok), ok.strip())

    def test_memory_limit_rejects_garbage_and_sql(self):
        for bad in ("", "3", "abc", "3GB'; drop table x; --", "-1GB"):
            with self.assertRaises(ValueError, msg=bad):
                g.valid_memory_limit(bad)

    def test_peak_rss_is_positive_number_or_none(self):
        v = g.peak_rss_mb()
        self.assertTrue(v is None or v > 0)


class SilverRunResolutionTests(unittest.TestCase):
    """--silver-run: bỏ qua thì tự lấy run duy nhất; nhiều run thì dừng rõ ràng; truyền thì phải đúng (dữ liệu run id TỰ TẠO)."""

    def test_default_is_not_pinned_to_a_run(self):
        self.assertIsNone(g.build_parser().parse_args([]).silver_run)
        self.assertEqual(g.build_parser().parse_args(["--silver-run", "abc"]).silver_run, "abc")

    def test_auto_picks_the_only_run(self):
        self.assertEqual(g.resolve_silver_run(["20261115_142158_233364"]), "20261115_142158_233364")

    def test_multiple_runs_stop_with_clear_message(self):
        with self.assertRaises(SystemExit) as ctx:
            g.resolve_silver_run(["20261115_142158_233364", "20261031_222552_210629"])
        message = str(ctx.exception)
        self.assertIn("2 run", message)
        self.assertIn("20261031_222552_210629", message)
        self.assertIn("20261115_142158_233364", message)
        self.assertIn("--silver-run", message)

    def test_no_run_stops(self):
        for runs in ([], [None]):
            with self.subTest(runs=runs), self.assertRaises(SystemExit):
                g.resolve_silver_run(runs)

    def test_requested_run_must_be_the_only_run(self):
        self.assertEqual(g.resolve_silver_run(["a"], "a"), "a")
        with self.assertRaises(SystemExit) as ctx:
            g.resolve_silver_run(["a"], "b")
        self.assertIn("Silver không chỉ có run b", str(ctx.exception))
        with self.assertRaises(SystemExit):
            g.resolve_silver_run(["a", "b"], "a")

    def test_check_silver_run_reads_parquet_files(self):
        import duckdb
        import pyarrow as pa
        import pyarrow.parquet as pq
        con = duckdb.connect()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                tmp = Path(tmp)
                for name, run in (("f1.parquet", "run_new"), ("f2.parquet", "run_new")):
                    pq.write_table(pa.table({"transform_run_id": [run, run], "x": [1, 2]}), tmp / name)
                files = [tmp / "f1.parquet", tmp / "f2.parquet"]
                self.assertEqual(g.check_silver_run(con, files), "run_new")                   # không truyền: tự lấy
                self.assertEqual(g.check_silver_run(con, files, "run_new"), "run_new")        # truyền đúng
                with self.assertRaises(SystemExit):
                    g.check_silver_run(con, files, "run_old")                                 # truyền sai
                pq.write_table(pa.table({"transform_run_id": ["run_old"], "x": [3]}), tmp / "f3.parquet")
                mixed = files + [tmp / "f3.parquet"]
                with self.assertRaises(SystemExit) as ctx:
                    g.check_silver_run(con, mixed)                                            # lẫn hai run: dừng
                self.assertIn("2 run", str(ctx.exception))
        finally:
            con.close()


class ProvinceMapFileTests(unittest.TestCase):
    def _write(self, rows):
        d = tempfile.mkdtemp()
        p = Path(d) / "m.csv"
        p.write_text("ma_nguon,ten_nguon,he_ma,ten_tinh_moi,loai,can_cu\n" + "\n".join(rows) + "\n", encoding="utf-8-sig")
        return p

    def test_blank_new_name_means_unmapped(self):
        p = self._write(["01,Thành phố Hà Nội,2 chữ số,Thành phố Hà Nội,tinh,x", "411,Tỉnh Thừa Thiên Huế,3 chữ số,,,"])
        code_to_new, new = g.load_province_map(p)
        self.assertIsNone(code_to_new["411"])
        self.assertEqual(new, {"Thành phố Hà Nội": {"ma_tinh": "01", "loai": "tinh"}})

    def test_same_code_two_targets_is_rejected(self):
        p = self._write(["01,a,2 chữ số,Tỉnh A,tinh,x", "01,b,2 chữ số,Tỉnh B,tinh,x"])
        with self.assertRaises(ValueError):
            g.load_province_map(p)

    def test_province_without_two_digit_code_is_rejected(self):
        p = self._write(["101,a,3 chữ số,Tỉnh A,tinh,x"])
        with self.assertRaises(ValueError):
            g.load_province_map(p)

    def test_special_codes_use_source_code(self):
        p = self._write(["824,Toàn quốc,3 chữ số,Toàn quốc,toan_quoc,x"])
        _, new = g.load_province_map(p)
        self.assertEqual(new["Toàn quốc"], {"ma_tinh": "824", "loai": "toan_quoc"})

    def test_real_file_has_34_provinces_and_two_specials(self):
        code_to_new, new = g.load_province_map(g.PROVINCE_CSV)
        by_loai = {}
        for info in new.values():
            by_loai[info["loai"]] = by_loai.get(info["loai"], 0) + 1
        self.assertEqual(by_loai, {"tinh": 34, "toan_quoc": 1, "ngoai_lanh_tho": 1})
        self.assertEqual(len({i["ma_tinh"] for i in new.values()}), 36)


class PowerBiViewTests(unittest.TestCase):
    """sql/gold/05_powerbi.sql: view cho Power BI giữ nguyên số dòng, ép năm cột numeric(38,15) sang double precision (DuckDB, không cần PostgreSQL)."""

    NUMERIC = ["so_luong", "don_gia", "gia_tri_uoc_tinh", "gia_don_vi_goc", "so_luong_goc"]

    def test_view_casts_numeric_columns_and_keeps_rows(self):
        import duckdb
        con = duckdb.connect()
        con.execute("create schema gold_staging")
        con.execute("create table gold_staging.fact_trung_thau (fact_id bigint, source_id text, date_key int, buyer_key int, product_key int, manufacturer_id int, "
                    "group_key int, origin_key int, contractor_key int, province_key int, nhieu_tinh boolean, ma_tbmt text, decision_date date, "
                    "so_luong decimal(38,15), don_gia decimal(38,15), gia_tri_uoc_tinh decimal(38,15), base_unit text, base_factor bigint, "
                    "gia_don_vi_goc decimal(38,15), so_luong_goc decimal(38,15), identity_tier text, price_flag text)")
        con.execute("insert into gold_staging.fact_trung_thau values (1,'a',20260101,1,1,1,1,1,1,1,false,'T1','2026-01-01',2,1500.5,1.7e15,'cai',1,1500.5,2,'unidentified','not_evaluated'), "
                    "(2,'b',20260102,1,1,1,1,1,1,1,false,null,null,null,null,null,null,null,null,null,'identified','none')")
        statements, after = g.split_schema_sql(g.POWERBI_SQL.read_text(encoding="utf-8"))
        self.assertEqual((len(statements), after), (1, []))
        for st in statements:
            con.execute(st)
        cur = con.execute("select * from gold_staging.v_fact_trung_thau_pbi order by fact_id")
        rows = cur.fetchall()
        types = {d[0]: str(d[1]) for d in cur.description}
        for c in self.NUMERIC:
            self.assertEqual(types[c], "DOUBLE", c)
        self.assertEqual([d[0] for d in cur.description],
                         [r[0] for r in con.execute("describe gold_staging.fact_trung_thau").fetchall()])   # cùng cột, cùng thứ tự
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0][15], 1.7e15)
        self.assertIsNone(rows[1][14])                       # NULL giữ NULL


if __name__ == "__main__":
    unittest.main()

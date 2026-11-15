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
        self.assertEqual(len(tables), 9)                    # 8 chiều + fact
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


if __name__ == "__main__":
    unittest.main()

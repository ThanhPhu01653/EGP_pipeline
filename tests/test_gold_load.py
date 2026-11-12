"""Test các hàm thuần của src/gold_load.py (tách nhà thầu, tỉnh, base_key, is_generic_model, đọc bảng ánh xạ tỉnh, tách DDL).

Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python -m unittest tests.test_gold_load -v
(Windows: set PYTHONPATH=src rồi .venv\\Scripts\\python.exe -m unittest tests.test_gold_load -v)
Dữ liệu trong test là TỰ TẠO theo dạng thật của Silver (chuỗi JSON); riêng test cuối đọc config/reference/tinh_cu_moi.csv thật (chỉ đọc).
"""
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

    def test_sample_takes_first_n_chunks(self):
        d = self._make([f"year_2023/month_1/equipments_2023-01-{a:02d}_2023-01-{b:02d}.parquet" for a, b in ((1, 8), (9, 16), (17, 24))])
        self.assertEqual([f.name for f in g.select_silver_files(d, 2)],
                         ["equipments_2023-01-01_2023-01-08.parquet", "equipments_2023-01-09_2023-01-16.parquet"])
        self.assertEqual(len(g.select_silver_files(d, 99)), 3)

    def test_sample_must_be_positive(self):
        with self.assertRaises(ValueError):
            g.select_silver_files(self._make(["a/equipments_2023-01-01_2023-01-08.parquet"]), 0)

    def test_unknown_file_names_go_last(self):
        d = self._make(["x/zzz.parquet", "x/equipments_2023-01-01_2023-01-08.parquet"])
        self.assertEqual([f.name for f in g.select_silver_files(d)], ["equipments_2023-01-01_2023-01-08.parquet", "zzz.parquet"])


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

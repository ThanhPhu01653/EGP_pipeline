"""Task 12/12: tên hiển thị của 9 nhóm Phụ lục 01 (N01-N09) thay cho mã trần.
Chạy: PYTHONPATH=src python -m unittest tests.test_group_names -v"""
import csv
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import display_clean as D  # noqa: E402
import gold_load as g  # noqa: E402

RULES = D.load_rules()
REF = ROOT / "config" / "reference" / "bhyt_phu_luc_01.csv"
CODES = [f"N0{i}" for i in range(1, 10)]


def write_names(rows):
    d = Path(tempfile.mkdtemp())
    f = d / "ten.csv"
    with open(f, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["ma", "so_nhom", "ten_day_du", "ten_chinh_thuc", "trang_pdf", "dong_trich", "nguon"])
        w.writeheader()
        w.writerows(rows)
    return f


class GroupNameConfigTests(unittest.TestCase):
    def test_config_has_all_nine_groups_with_source_columns(self):
        with open(ROOT / "config" / "nhom_phu_luc_ten.csv", encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual([r["ma"] for r in rows], CODES)
        for r in rows:
            self.assertTrue(r["nguon"].strip() and r["dong_trich"].strip(), r["ma"])             # mỗi tên có nguồn và dòng trích
            self.assertTrue(1 <= int(r["trang_pdf"]) <= 49, r["ma"])                              # số trang PDF của văn bản 14/VBHN-BYT (49 trang)

    def test_full_name_equals_the_reference_csv_title(self):
        ref = {}
        with open(REF, encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                ref[r["nhom"]] = r["ten_nhom"]
        names = D.load_group_names()
        self.assertEqual(sorted(names), CODES)
        for ma in CODES:
            self.assertEqual(names[ma]["ten_day_du"], ref[ma], ma)                                # tiêu đề đầy đủ = cột ten_nhom của bảng tham chiếu

    def test_display_name_format_and_limit(self):
        names = D.load_group_names()
        for i, ma in enumerate(CODES, 1):
            shown = names[ma]["ten_hien_thi"]
            self.assertTrue(shown.startswith(f"Nhóm {i}: "), shown)
            self.assertLessEqual(len(shown), RULES["gioi_han_nhom"])
            self.assertNotEqual(shown, ma)
        self.assertEqual(len({v["ten_hien_thi"] for v in names.values()}), 9)                     # không trùng: ràng buộc UNIQUE (nhom_cap_1, nhom_cap_2)

    def test_long_name_is_cut_at_a_word_and_full_name_kept(self):
        long = "Bơm kim tiêm dây truyền găng tay và thiết bị y tế sử dụng trong chăm sóc người bệnh"
        f = write_names([{"ma": "N03", "so_nhom": "3", "ten_day_du": "Nhóm 3. " + long, "ten_chinh_thuc": long, "trang_pdf": "14", "dong_trich": "x", "nguon": "y"}])
        got = D.load_group_names(f, RULES)["N03"]
        self.assertTrue(got["ten_hien_thi"].endswith("…"))
        self.assertLessEqual(len(got["ten_hien_thi"]), RULES["gioi_han_nhom"])
        self.assertIn(got["ten_hien_thi"][:-1], "Nhóm 3: " + long)
        self.assertTrue(("Nhóm 3: " + long).startswith(got["ten_hien_thi"][:-1]))
        self.assertEqual((("Nhóm 3: " + long)[len(got["ten_hien_thi"][:-1])]), " ")                 # cắt đúng ranh giới từ
        self.assertEqual(got["ten_day_du"], "Nhóm 3. " + long)                                    # bản đầy đủ không cắt

    def test_missing_name_is_an_error(self):
        f = write_names([{"ma": "N01", "so_nhom": "1", "ten_day_du": "x", "ten_chinh_thuc": "", "trang_pdf": "1", "dong_trich": "x", "nguon": "y"}])
        with self.assertRaises(ValueError):
            D.load_group_names(f, RULES)


class GroupDimensionTests(unittest.TestCase):
    def build(self, pairs):
        con = duckdb.connect()
        con.execute("create table silver(product_group_l1 varchar, product_group_l2 varchar)")
        con.executemany("insert into silver values (?, ?)", pairs)
        g.build_group_dimension(con)
        return con

    def test_codes_keep_keys_and_get_names_other_groups_unchanged(self):
        pairs = [("Vật tư y tế", "N07"), ("Vật tư y tế", "N01"), ("Hóa chất, sinh phẩm xét nghiệm", "Hóa chất, sinh phẩm xét nghiệm"), ("Vật tư, vật phẩm khác", "Khí y tế"), ("Vật tư y tế", "N07")]
        con = self.build(pairs)
        keys_src = dict(((l1, l2), k) for k, l1, l2 in con.execute("select group_key, l1, l2 from d_group_src").fetchall())
        # thứ tự khóa theo cặp GỐC (cấp 1, cấp 2): giống hệt cách đánh số trước khi có tên
        self.assertEqual(sorted(keys_src, key=keys_src.get), sorted(set(pairs)))
        rows = {r[0]: r for r in con.execute("select group_key, nhom_cap_1, nhom_cap_2, ma_nhom_phu_luc, ten_nhom_day_du from d_group").fetchall()}
        n07 = rows[keys_src[("Vật tư y tế", "N07")]]
        self.assertTrue(n07[2].startswith("Nhóm 7: ") and n07[3] == "N07" and n07[4].startswith("Nhóm 7. "))
        self.assertEqual(rows[keys_src[("Vật tư, vật phẩm khác", "Khí y tế")]][2:], ("Khí y tế", None, None))                  # nhóm không thuộc Phụ lục 01: giữ nguyên
        self.assertEqual(rows[-1][1:3], (g.UNKNOWN, g.UNKNOWN))
        self.assertEqual(len(rows), 5)                                                                                          # 4 nhóm + dòng -1

    def test_fact_join_uses_the_original_pair(self):
        con = self.build([("Vật tư y tế", "N07"), ("Vật tư y tế", "N09")])
        con.execute("create table s(l1 varchar, l2 varchar)")
        con.executemany("insert into s values (?, ?)", [("Vật tư y tế", "N07"), ("Vật tư y tế", "N07"), ("Vật tư y tế", "N09"), ("Vật tư y tế", "N05")])
        got = con.execute("select s.l2, coalesce(g.group_key, -1) from s left join d_group_src g on g.l1 = s.l1 and g.l2 = s.l2 order by 1, 2").fetchall()
        keys = dict(con.execute("select l2, group_key from d_group_src").fetchall())
        self.assertEqual(got, [("N05", -1), ("N07", keys["N07"]), ("N07", keys["N07"]), ("N09", keys["N09"])])

    def test_code_without_a_configured_name_falls_back_to_the_code(self):
        with mock.patch.object(D, "load_group_names", return_value={}):
            con = self.build([("Vật tư y tế", "N07")])
        # N0x không có trong config: hiện mã và thiếu tiêu đề đầy đủ; reconcile (điều kiện 'nhóm Phụ lục 01 có tên') sẽ báo lỗi
        self.assertEqual(con.execute("select nhom_cap_2, ma_nhom_phu_luc, ten_nhom_day_du from d_group where group_key <> -1").fetchone(), ("N07", "N07", None))


if __name__ == "__main__":
    unittest.main()

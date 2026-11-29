"""Kiểm tra reports/tra_danh_muc/check_quotes.py: quy đổi giá, nhãn 4 mức, khớp loại hàng + đơn vị gốc, ghi/đọc Excel.
Chạy: PYTHONPATH=src python -m unittest tests.test_check_quotes -v"""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "reports" / "tra_danh_muc"))
import check_quotes as cq  # noqa: E402
from loai_hang import default_catalog  # noqa: E402


def stat(ma, unit, p25, med, p75, n=10, cs=12, ok=True):
    return {"ma_loai_hang": ma, "ten_loai_hang": ma, "don_vi_goc": unit, "cua_so_thang": cs, "so_dong_sach": n, "p25": p25, "trung_vi": med, "p75": p75,
            "du_lieu_du": ok, "ngay_moc_du_lieu": "2026-11-22"}


class NumberTests(unittest.TestCase):
    def test_dotted_thousands_text_is_vnd_and_plain_numbers_follow_the_file_unit(self):
        self.assertEqual(cq.parse_number("48.000.000"), (48000000.0, "text_vnd"))
        self.assertEqual(cq.parse_number("120"), (120.0, "numeric"))
        self.assertEqual(cq.parse_number("abc"), (None, None))
        self.assertEqual(cq.to_vnd(48000000.0, "text_vnd"), (48000000.0, "đồng", False))
        self.assertEqual(cq.to_vnd(48000000.0, "text_vnd", "nghin_dong")[0], 48000000.0)        # chuỗi có dấu chấm: luôn là đồng
        self.assertEqual(cq.to_vnd(120.0, "numeric")[:2], (120.0, "đồng, theo --don-vi-tien"))   # mặc định đồng: không đoán theo độ lớn
        self.assertEqual(cq.to_vnd(120.0, "numeric", "nghin_dong")[0], 120000.0)
        self.assertEqual(cq.to_vnd(350000.0, "numeric")[0], 350000.0)                            # ô 350000 gõ số thật là 350.000 đồng, không phải 350 triệu
        self.assertEqual(cq.to_vnd(350000.0, "numeric", "nghin_dong")[0], 350000000.0)

    def test_small_number_with_decimals_is_flagged_not_multiplied(self):
        value, note, doubt = cq.to_vnd(150.5, "numeric")                                           # Excel đọc "150.500" thành 150,5
        self.assertEqual((value, doubt), (150.5, True))
        self.assertFalse(cq.to_vnd(150.0, "numeric")[2])
        self.assertFalse(cq.to_vnd(1500.5, "numeric")[2])
        self.assertFalse(cq.to_vnd(150.5, "text_vnd")[2])


class LabelTests(unittest.TestCase):
    ST = stat("X", "ml", 80, 100, 120)

    def test_four_levels_plus_not_enough_data(self):
        self.assertEqual(cq.label(100, self.ST), ("Trong mức phổ biến", 0.0))
        self.assertEqual(cq.label(150, self.ST)[0], "Cao hơn mức phổ biến")
        self.assertEqual(cq.label(50, self.ST)[0], "Thấp hơn mức phổ biến")
        self.assertEqual(cq.label(1000, self.ST)[0], "Nghi sai số hoặc sai đơn vị")      # đúng 10 lần trung vị
        self.assertEqual(cq.label(10, self.ST)[0], "Nghi sai số hoặc sai đơn vị")        # đúng 0,1 lần
        self.assertEqual(cq.label(999, self.ST)[0], "Cao hơn mức phổ biến")
        self.assertEqual(cq.label(100, stat("X", "ml", 80, 100, 120, n=2, ok=False))[0], "Chưa đủ dữ liệu")
        self.assertEqual(cq.label(None, self.ST)[0], "Chưa đủ dữ liệu")
        self.assertEqual(cq.label(150, self.ST)[1], 50.0)                               # % chênh so với trung vị


class CheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat = default_catalog(ROOT)

    def run_check(self, name, unit, price, stats, desc=""):
        q = {"stt": "1", "ten": name, "mo_ta": desc, "don_vi": unit, "khoi_luong": 10, "gia_vnd": price, "ghi_chu_gia": ""}
        return cq.check([q], self.cat, stats)[0]

    def test_match_by_loai_hang_and_base_unit(self):
        stats = [stat("SH.CHOL.THUOC_THU", "ml", 4000, 5270, 6500), stat("SH.CHOL.THUOC_THU", "test", 9000, 12000, 15000)]
        r = self.run_check("CHOLESTEROL", "Ml", 7000, stats)
        self.assertEqual((r["ma_loai_hang"], r["don_vi_goc"], r["nhan"]), ("SH.CHOL.THUOC_THU", "ml", "Cao hơn mức phổ biến"))
        self.assertAlmostEqual(r["phan_tram_chenh_so_voi_trung_vi"], 32.8, places=1)
        self.assertEqual(r["cua_so_thang"], 12)
        r2 = self.run_check("CHOLESTEROL", "test", 12000, stats)
        self.assertEqual(r2["nhan"], "Trong mức phổ biến")                              # cùng loại hàng, đơn vị khác: thống kê riêng

    def test_other_unit_is_listed_not_compared(self):
        r = self.run_check("CHOLESTEROL", "hộp", 7000, [stat("SH.CHOL.THUOC_THU", "ml", 4000, 5270, 6500)])
        self.assertEqual(r["nhan"], "Khác đơn vị gốc: chỉ liệt kê")
        self.assertEqual(r["don_vi_goc"], "ml")

    def test_unmatched_line_gets_three_suggestions_and_needs_confirmation(self):
        r = self.run_check("Test nhanh chẩn đoán sốt xuất huyết", "test", 20000, [])
        self.assertEqual((r["ma_loai_hang"], r["nhan"], r["can_xac_nhan"]), ("", "Chưa có loại hàng", "Cần xác nhận"))
        self.assertTrue(r["goi_y_loai_hang"])
        self.assertLessEqual(len(r["goi_y_loai_hang"].split(" | ")), 3)
        self.assertIn("TN-DENGUE", r["goi_y_loai_hang"])

    def test_accessory_is_not_matched_to_main_product(self):
        r = self.run_check("Nắp ống PCR 0.1mL", "hộp", 100000, [stat("PCR-ONG.0.1", "hộp", 1, 2, 3)])
        self.assertEqual(r["ma_loai_hang"], "")

    def test_no_stats_for_matched_loai_hang_is_not_enough_data(self):
        r = self.run_check("Giường bệnh nhân", "cái", 10000000, [])
        self.assertEqual((r["ma_loai_hang"], r["nhan"]), ("GIUONG-BN", "Chưa đủ dữ liệu"))


class FileTests(unittest.TestCase):
    def test_csv_quotes_use_total_divided_by_quantity(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "q.csv"
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                w = csv.writer(f)
                w.writerow(["STT", "Tên hàng hóa", "Đơn vị tính", "Khối lượng", "Đơn giá", "Thành tiền"])
                w.writerow(["1", "Cholesterol", "ml", "400", "3", "1.200.000"])         # Excel đọc "3.000" thành 3: không dùng ô đơn giá
                w.writerow(["2", "Nước cất 2 lần", "lít", "10", "", ""])
            q = cq.read_quotes(path)
            self.assertEqual(len(q), 2)
            self.assertAlmostEqual(q[0]["gia_vnd"], 3000.0)
            self.assertIn("thành tiền", q[0]["ghi_chu_gia"])
            self.assertIsNone(q[1]["gia_vnd"])

    def test_unit_option_applies_to_whole_file_and_decimals_need_confirmation(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "q.csv"
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                w = csv.writer(f)
                w.writerow(["STT", "Tên hàng hóa", "Đơn vị tính", "Khối lượng", "Đơn giá", "Thành tiền"])
                w.writerow(["1", "Cholesterol", "ml", "10", "", "350000"])
                w.writerow(["2", "Nước cất 2 lần", "lít", "1", "", "150.5"])
            q = cq.read_quotes(path)
            self.assertAlmostEqual(q[0]["gia_vnd"], 35000.0)
            self.assertFalse(q[0]["nghi_don_vi_tien"])
            self.assertAlmostEqual(q[1]["gia_vnd"], 150.5)                                         # không tự nhân 1000
            self.assertTrue(q[1]["nghi_don_vi_tien"])
            self.assertAlmostEqual(cq.read_quotes(path, "nghin_dong")[0]["gia_vnd"], 35000000.0)
            row = cq.check([q[1]], default_catalog(ROOT), [])[0]
            self.assertIn("Cần xác nhận đơn vị tiền", row["can_xac_nhan"])

    def test_xlsx_roundtrip_and_vidu_layout(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "out.xlsx"
            cq.write_xlsx(path, ["a", "b"], [{"a": "x & y", "b": 1.5}, {"a": "z", "b": ""}])
            rows = cq.read_xlsx_rows(path)
            self.assertEqual(rows[0], {"A": "a", "B": "b"})
            self.assertEqual(rows[1]["A"], "x & y")
            self.assertEqual(rows[1]["B"], "1.5")
        vidu = ROOT / "reports" / "loai_hang_v1" / "input" / "vidu.xlsx"
        if vidu.exists():                                                                  # thư mục input bị .gitignore: chỉ chạy khi có
            q = cq.read_quotes(vidu)
            self.assertEqual(len(q), 50)
            self.assertAlmostEqual(q[0]["gia_vnd"], 120000.0)                              # 48.000.000 / 400


if __name__ == "__main__":
    unittest.main()

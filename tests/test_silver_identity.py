"""Kiểm tra tích hợp định danh (identity_tier, comparison_key) vào Silver.

Chạy: PYTHONPATH=src .venv-docker/bin/python -m unittest tests.test_silver_identity -v
Các dòng bên dưới là dữ liệu TỰ TẠO (cấu trúc Bronze), trừ khi ghi chú khác.
"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import equipments_silver as silver
from equipment_normalization import identity, origins


def bronze_row(manufacturer, model, unit="hộp"):
    return {
        "id": "ID-1", "maTbmt": "TB-1", "maCdt": "CDT-1",
        "tenThietBi": "Thiết bị", "kyMaHieu": model, "nhanHieu": "x",
        "hangSanXuat": manufacturer, "xuatXu": "Đức", "donViTinh": unit,
        "khoiLuongDouble": "1", "donGia": "10",
        "ngayDangTaiKqlcnt": "2026-10-01T08:00:00",
        "ngayBanHanhQuyetDinh": "2026-09-30T08:00:00",
        "winningCode": ["S"], "winningName": ["N"], "diaDiem": [],
    }


class SilverIdentityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        silver.unit_normalization.load_rules()
        origins.load_rules()
        identity.load_rules()
        silver.cached_unit_fields.cache_clear()
        silver.cached_origin_fields.cache_clear()
        silver.cached_identity_fields.cache_clear()

    def transform(self, manufacturer, model, unit="hộp"):
        record, _ = silver.transform_equipment(
            bronze_row(manufacturer, model, unit), "bronze.jsonl", 1
        )
        return record

    def test_identified_builds_comparison_key(self):
        record = self.transform("Bio-Rad Laboratories Inc.", "ABC-123", "hộp")
        self.assertEqual(record["manufacturer_status"], "accepted")
        self.assertEqual(record["model_status"], "present")
        self.assertIn(record["unit_status"], silver.IDENTITY_UNIT_STATUSES)
        self.assertEqual(record["identity_tier"], "identified")
        self.assertEqual(
            record["comparison_key"],
            f"bio rad laboratories|abc123|{record['unit_standard']}",
        )
        # Giá trị gốc không đổi.
        self.assertEqual(record["model_raw"], "ABC-123")
        self.assertEqual(record["model"], "ABC-123")
        self.assertEqual(record["manufacturer_raw"], "Bio-Rad Laboratories Inc.")

    def test_model_kr_of_mpv_converges_to_one_key(self):
        # Mô phỏng 3 cách viết hãng Nhựa y tế Việt Nam (xem learning.md 2.3).
        keys = {
            self.transform(name, "KR", "cái")["comparison_key"]
            for name in (
                "Công ty cổ phần nhựa y tế Việt Nam",
                "CTCP Nhựa y tế Việt Nam",
                "công ty cp nhựa y tế việt nam",
            )
        }
        self.assertEqual(keys, {"nhựa y tế việt nam|kr|cái"})

    def test_unit_not_standardized_is_unidentified_without_key(self):
        record = self.transform("Bio-Rad Laboratories Inc.", "ABC-123", "đơn vị lạ ???")
        self.assertNotIn(record["unit_status"], silver.IDENTITY_UNIT_STATUSES)
        self.assertEqual(record["identity_tier"], "unidentified")
        self.assertIsNone(record["comparison_key"])

    def test_pending_for_review_or_country_only(self):
        review = self.transform("ABC manufactured for XYZ Corp", "M1")
        self.assertEqual(review["manufacturer_status"], "needs_review")
        self.assertEqual(review["identity_tier"], "pending")
        self.assertIsNone(review["comparison_key"])
        country = self.transform("Đức", "M1")
        self.assertEqual(country["manufacturer_status"], "country_only")
        self.assertEqual(country["identity_tier"], "pending")
        self.assertIsNone(country["comparison_key"])

    def test_unidentified_when_model_not_present_or_manufacturer_empty(self):
        for manufacturer, model in (
            ("Bio-Rad Laboratories Inc.", None),
            ("Bio-Rad Laboratories Inc.", "-"),
            ("ABC manufactured for XYZ Corp", None),
            (None, "M1"),
        ):
            with self.subTest(manufacturer=manufacturer, model=model):
                record = self.transform(manufacturer, model)
                self.assertEqual(record["identity_tier"], "unidentified")
                self.assertIsNone(record["comparison_key"])

    def test_derive_tier_excludes_auto_corrected_unit(self):
        fields = {
            "manufacturer_status": "accepted", "manufacturer_key": "abc",
            "model_status": "present", "model_match_key": "m1", "model_loose": "m1",
        }
        self.assertEqual(
            silver.derive_identity_tier(fields, "auto_corrected", "hộp"),
            ("unidentified", None),
        )
        self.assertEqual(
            silver.derive_identity_tier(fields, "mapped", "hộp"),
            ("identified", "abc|m1|hộp"),
        )

    def test_no_generic_model_flag_in_schema(self):
        self.assertFalse([n for n in silver.SCHEMA.names if "generic" in n])

    def test_schema_and_parquet_record(self):
        for name in (
            "manufacturer_key", "manufacturer_status", "manufacturer_rule",
            "model_match_key", "model_loose", "model_status", "comparison_key", "identity_tier",
        ):
            self.assertIn(name, silver.SCHEMA.names)
        record, issues = silver.transform_equipment(
            bronze_row("Bio-Rad Laboratories Inc.", "ABC-123"), "b.jsonl", 1
        )
        prepared = silver.prepare_parquet_record(record, issues, "2026-10-01_2026-10-08", "t")
        import pyarrow as pa
        table = pa.Table.from_pylist([prepared], schema=silver.SCHEMA)
        self.assertEqual(table.num_rows, 1)

    def test_checkpoint_windows_path_is_mapped(self):
        path = silver.resolve_checkpoint_path(
            "D:\\1 TaiLieuHocTap\\EGP_pipeline\\data\\bronze\\equipments\\year_2023\\a.jsonl"
        )
        self.assertEqual(
            path, silver.PROJECT_DIR / "data/bronze/equipments/year_2023/a.jsonl"
        )
        self.assertEqual(
            silver.resolve_checkpoint_path("data/bronze/x.jsonl"),
            silver.PROJECT_DIR / "data/bronze/x.jsonl",
        )


if __name__ == "__main__":
    unittest.main()

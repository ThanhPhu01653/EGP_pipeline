"""Kiểm tra resolve_checkpoint_path() của src/equipments_silver.py.

Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python -m unittest tests.test_checkpoint_path -v
Chuỗi đường dẫn bên dưới là TỰ TẠO theo dạng thật của config/equipments_checkpoint.json,
riêng test cuối đọc checkpoint thật (chỉ đọc, không sửa).
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import equipments_silver as silver

ROOT = silver.PROJECT_DIR


def _local_bronze_available():
    """True when data/bronze contains at least one .jsonl file (data/ is not distributed)."""
    bronze = ROOT / "data" / "bronze"
    return bronze.is_dir() and next(bronze.rglob("*.jsonl"), None) is not None


class ResolveCheckpointPathTests(unittest.TestCase):
    def test_windows_absolute_path_maps_into_project(self):
        raw = (
            "D:\\1 TaiLieuHocTap\\ĐỒ ÁN 2\\EGP_pipeline\\data\\bronze\\equipments"
            "\\year_2023\\month_1\\equipments_2023-01-01_2023-01-08.jsonl"
        )
        self.assertEqual(
            silver.resolve_checkpoint_path(raw),
            ROOT / "data/bronze/equipments/year_2023/month_1/equipments_2023-01-01_2023-01-08.jsonl",
        )

    def test_windows_path_with_forward_slashes_and_drive(self):
        self.assertEqual(
            silver.resolve_checkpoint_path("D:/EGP_pipeline/data/bronze/x.jsonl"),
            ROOT / "data/bronze/x.jsonl",
        )

    def test_posix_relative_path_keeps_old_behaviour(self):
        self.assertEqual(
            silver.resolve_checkpoint_path("data/bronze/x.jsonl"),
            ROOT / "data/bronze/x.jsonl",
        )
        # Tương đối nhưng không có 'data': xử lý cũ (gắn vào PROJECT_DIR), không báo lỗi.
        self.assertEqual(
            silver.resolve_checkpoint_path("other/x.jsonl"), ROOT / "other/x.jsonl"
        )

    @unittest.skipIf(
        os.name == "nt",
        "kiểm ngữ nghĩa đường dẫn Linux: trên Windows '/project/...' thiếu ổ đĩa nên không phải đường dẫn tuyệt đối",
    )
    def test_posix_absolute_path_is_unchanged(self):
        self.assertEqual(
            silver.resolve_checkpoint_path("/project/data/bronze/x.jsonl"),
            Path("/project/data/bronze/x.jsonl"),
        )

    def test_windows_path_without_data_directory_raises_clear_error(self):
        for raw in (
            "D:\\EGP_pipeline\\bronze\\equipments\\x.jsonl",
            "C:\\temp\\x.jsonl",
            "D:x.jsonl",
        ):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError) as caught:
                    silver.resolve_checkpoint_path(raw)
                self.assertIn("Khong anh xa duoc duong dan Windows", str(caught.exception))
                self.assertIn(raw, str(caught.exception))

    def test_data_must_be_a_whole_directory_name(self):
        # 'database' và 'data.jsonl' không phải thư mục 'data' → không đoán.
        with self.assertRaises(ValueError):
            silver.resolve_checkpoint_path("D:\\proj\\database\\x.jsonl")
        with self.assertRaises(ValueError):
            silver.resolve_checkpoint_path("D:\\proj\\data.jsonl")

    def test_load_entries_uses_resolver_for_windows_checkpoint(self):
        checkpoint = (
            '{"completed": {"2023-01-01_2023-01-08": {"path": '
            '"D:\\\\x\\\\data\\\\bronze\\\\equipments\\\\a.jsonl", "rows": 0}}}'
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "checkpoint.json"
            path.write_text(checkpoint, encoding="utf-8")
            with patch.object(silver, "CHECKPOINT_PATH", path), \
                    patch.object(silver, "PROCESS_ALL_CHUNKS", True):
                entries = silver.load_entries()
        self.assertEqual(
            entries,
            [("2023-01-01_2023-01-08", (ROOT / "data/bronze/equipments/a.jsonl").resolve(), 0)],
        )

    @unittest.skipUnless(silver.CHECKPOINT_PATH.exists(), "không có checkpoint thật")
    @unittest.skipUnless(
        _local_bronze_available(), "requires local Bronze data (not distributed)"
    )
    def test_real_checkpoint_paths_all_resolve_to_existing_bronze_files(self):
        completed = json.loads(
            silver.CHECKPOINT_PATH.read_bytes().decode("utf-8-sig")
        )["completed"]
        self.assertTrue(completed)
        missing = [
            key
            for key, saved in completed.items()
            if not silver.resolve_checkpoint_path(saved["path"]).exists()
        ]
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()

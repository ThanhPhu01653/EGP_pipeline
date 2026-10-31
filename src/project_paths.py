"""Đường dẫn dùng chung: thư mục gốc dự án lấy từ vị trí file, không ghi cứng (chạy được trong Docker và trên Windows)."""
from pathlib import Path


def project_root() -> Path:
    """Thư mục gốc dự án = cha của src/ (file này nằm ở <gốc>/src/project_paths.py)."""
    return Path(__file__).resolve().parent.parent

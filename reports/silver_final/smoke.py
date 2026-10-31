"""Smoke test Silver trên MỘT chunk thật (2025-01-17_2025-01-24) vào /tmp/smoke_final; không ghi vào data/silver, reports/silver, logs."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import tempfile, json, shutil, sys
from pathlib import Path
import equipments_silver as s
CHUNK = "2025-01-17_2025-01-24"
tmp = Path(tempfile.gettempdir()) / "smoke_final"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
ck = json.loads((project_root() / "config/equipments_checkpoint.json").read_bytes().decode("utf-8-sig"))
entry = ck["completed"][CHUNK]
path = s.resolve_checkpoint_path(entry["path"])
(tmp / "ck.json").write_text(json.dumps({"completed": {CHUNK: {"path": str(path), "rows": entry["rows"]}}}), encoding="utf-8")
s.CHECKPOINT_PATH = tmp / "ck.json"; s.SILVER_DIR = tmp / "silver"; s.REPORT_DIR = tmp / "reports"; s.LOG_DIR = tmp / "logs"; s.CSV_PATH = tmp / "equipments.csv"
s.main()
print(sorted(p.name for p in (tmp / "silver").rglob("*.parquet")))

"""Chạy src/equipments_silver.py đầy đủ và in thời gian + RAM đỉnh của tiến trình con (không có /usr/bin/time trong sandbox)."""
import resource
import subprocess
import sys
import time

t = time.time()
p = subprocess.run([sys.executable, "src/equipments_silver.py"], cwd="/project")
el = time.time() - t
r = resource.getrusage(resource.RUSAGE_CHILDREN)
print(f"EXIT={p.returncode} elapsed={el:.1f}s ({el / 60:.2f} min) child_maxrss={r.ru_maxrss / 1024:.0f} MB")

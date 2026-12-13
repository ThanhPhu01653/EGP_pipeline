# Tach file Performance Analyzer (JSON) theo thao tac nguoi dung, tinh thoi gian ca thao tac.
# Dung: python -X utf8 do_hieu_nang_1312.py do_hieu_nang_1312.json
#
# Thoi gian ca thao tac = tu luc "User Action" den luc bieu do CUOI CUNG cua thao tac ve xong.
# Cac bieu do (Visual Container Lifecycle) thuoc cung mot thao tac duoc gom thanh mot cum:
# bat dau tu luc thao tac (cho phep bieu do bat dau som toi da 300 ms, vi o tim ve lai truoc),
# noi tiep cac bieu do co thoi diem bat dau cach nhau < 400 ms. Bieu do le sau do (o tim ve lai
# do mat tieu diem) cach cum > 400 ms nen bi loai.
import json, sys, statistics as st
from datetime import datetime, timedelta

GAP = timedelta(milliseconds=400)
PRE = timedelta(milliseconds=300)

d = json.load(open(sys.argv[1], encoding="utf-8"))
ev = d["events"]
T = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M:%S.%fZ")
acts = [e for e in ev if e["name"] == "User Action"
        and e["metrics"]["sourceLabel"] not in ("UserAction_StartedMonitoring", "UserAction_ChangeModel")]
vis = sorted((e for e in ev if e["name"] == "Visual Container Lifecycle" and e.get("end")),
             key=lambda e: T(e["start"]))
rows = []
for a in acts:
    t = T(a["start"])
    cluster, last = [], None
    for v in vis:
        s = T(v["start"])
        if s < t - PRE:
            continue
        if last is not None and s - last > GAP:
            break
        if last is None and s > t + timedelta(milliseconds=800):
            break
        cluster.append(v)
        last = max(last, s) if last else s
    end = max(T(v["end"]) for v in cluster)
    rows.append((a["metrics"]["sourceLabel"].replace("UserAction_", ""), t, (end - t).total_seconds() * 1000))

t0 = rows[0][1]
print("stt  giay  loai          ca_thao_tac_ms")
for i, (k, t, ms) in enumerate(rows, 1):
    print(f"{i:>3} {(t - t0).total_seconds():>6.1f}  {k:<13} {ms:>8.0f}")

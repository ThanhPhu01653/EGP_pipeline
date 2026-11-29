"""Đo tần suất (số sản phẩm chứa từ) của từ CÓ DẤU trong tên hiển thị v4, cho việc chọn ngưỡng 'từ hiếm' của dung sai lỗi gõ."""
import collections, re, sys, unicodedata
import duckdb
from pathlib import Path
con = duckdb.connect(str(Path(__file__).resolve().parents[2] / "data" / "work_loai_hang.duckdb"), read_only=True)
con.execute("set memory_limit='1GB'; set threads=1")
cnt = collections.Counter()
for (n,) in con.execute("select ten_hien_thi from prod4").fetchall():
    for w in set(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", (n or "").lower()))):
        cnt[w] += 1
print(len(cnt), "từ khác nhau")
for w in "canul catheter thanh dđịnh điịnh tess tesr text nhuộm bình khẩu khăn chai tert diph phanh etest antin khanh khuay nhoi chạc chốt test nhanh định đinh anti canula tinh".split():
    print(w, cnt.get(unicodedata.normalize("NFC", w), 0))
import json
json.dump(cnt, open("/project/logs/word_freq_v4.json", "w", encoding="utf-8"), ensure_ascii=False)

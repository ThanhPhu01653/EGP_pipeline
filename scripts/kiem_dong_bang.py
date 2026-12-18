"""Kiểm bản đóng băng dữ liệu (19/12/2026): tính lại mã băm và so với bản kê docs/dong_bang_1912.md.

Đo ba thứ:
  1. SHA-256 của từng tệp git theo dõi trong config/, sql/, src/ (băm nội dung đã commit ở --ref, không phải
     tệp trên đĩa, để kết quả không đổi theo kiểu xuống dòng của từng máy). Mã băm bộ luật = SHA-256 của danh sách
     "<sha256>  <đường dẫn>" đã sắp xếp theo đường dẫn, mỗi dòng kết thúc bằng \\n.
  2. SHA-256 và số dòng của từng tệp Parquet trong thư mục Silver (số dòng đọc từ phần đầu tệp, không đọc dữ liệu).
  3. SHA-256 của tệp sao lưu Gold (nếu có trên máy; tệp này không nằm trong kho).

Dùng:
  python scripts/kiem_dong_bang.py                 # so với bản kê, mã thoát 0 nếu khớp hết
  python scripts/kiem_dong_bang.py --in-bang       # in các bảng Markdown để dán vào bản kê (lúc đóng băng)

Cần: git trong PATH và pyarrow (chỉ để đọc số dòng Parquet). Không kết nối cơ sở dữ liệu, không ghi gì.
"""
import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THU_MUC_MA = ("config", "sql", "src")
SILVER_MAC_DINH = "data/silver/equipments"
DUMP_MAC_DINH = "data/backup/gold_20261213.dump"
BAN_KE_MAC_DINH = "docs/dong_bang_1912.md"


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for khoi in iter(lambda: f.read(1 << 20), b""):
            h.update(khoi)
    return h.hexdigest()


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def bam_ma_nguon(ref):
    """{đường dẫn: sha256} của tệp git theo dõi trong config/, sql/, src/ tại ref (nội dung blob đã commit)."""
    ds = git("ls-tree", "-r", "--name-only", "-z", ref, *THU_MUC_MA).decode("utf-8").split("\0")
    return {p: sha256_bytes(git("show", f"{ref}:{p}")) for p in sorted(x for x in ds if x)}


def ma_bo_luat(bam):
    noi_dung = "".join(f"{sha}  {p}\n" for p, sha in sorted(bam.items()))
    return sha256_bytes(noi_dung.encode("utf-8"))


def bam_silver(thu_muc):
    """{đường dẫn tương đối posix: (số dòng, sha256)} của mọi tệp .parquet dưới thư mục Silver."""
    import pyarrow.parquet as pq
    goc = ROOT / thu_muc
    kq = {}
    for f in sorted(goc.rglob("*.parquet")):
        kq[f.relative_to(ROOT).as_posix()] = (pq.ParquetFile(f).metadata.num_rows, sha256_file(f))
    return kq


def in_bang(ref, silver, dump):
    nguon = bam_ma_nguon(ref)
    sv = bam_silver(silver)
    print(f"Mã băm bộ luật: `{ma_bo_luat(nguon)}`\n")
    print("| Tệp | SHA-256 |\n|---|---|")
    for p, sha in nguon.items():
        print(f"| `{p}` | `{sha}` |")
    print(f"\nSố tệp: {len(nguon)}\n")
    print("| Tệp Parquet | Số dòng | SHA-256 |\n|---|---:|---|")
    for p, (n, sha) in sv.items():
        print(f"| `{p}` | {n} | `{sha}` |")
    print(f"\nSố tệp Parquet: {len(sv)}; tổng số dòng: {sum(n for n, _ in sv.values())}")
    d = ROOT / dump
    if d.exists():
        print(f"\nDump: `{dump}` {d.stat().st_size} byte, SHA-256 `{sha256_file(d)}`")


def doc_ban_ke(duong_dan):
    txt = Path(duong_dan).read_text(encoding="utf-8")
    nguon, silver = {}, {}
    for m in re.finditer(r"^\| `([^`]+)` \| `([0-9a-f]{64})` \|\s*$", txt, re.M):
        nguon[m.group(1)] = m.group(2)
    for m in re.finditer(r"^\| `([^`]+\.parquet)` \| (\d+) \| `([0-9a-f]{64})` \|\s*$", txt, re.M):
        silver[m.group(1)] = (int(m.group(2)), m.group(3))
    ma = re.search(r"Mã băm bộ luật:\s*`([0-9a-f]{64})`", txt)
    dump = re.search(r"Dump: `([^`]+)` (\d+) byte, SHA-256 `([0-9a-f]{64})`", txt)
    return nguon, silver, (ma.group(1) if ma else None), (dump.groups() if dump else None)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref", default="HEAD", help="commit/tag để băm mã nguồn (mặc định HEAD)")
    ap.add_argument("--silver", default=SILVER_MAC_DINH)
    ap.add_argument("--dump", default=DUMP_MAC_DINH)
    ap.add_argument("--ban-ke", default=BAN_KE_MAC_DINH)
    ap.add_argument("--in-bang", action="store_true", help="in bảng Markdown (không so sánh)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.in_bang:
        in_bang(a.ref, a.silver, a.dump)
        return 0

    nguon_ke, silver_ke, ma_ke, dump_ke = doc_ban_ke(ROOT / a.ban_ke)
    loi = []

    nguon = bam_ma_nguon(a.ref)
    for p in sorted(set(nguon) | set(nguon_ke)):
        if p not in nguon_ke:
            loi.append(f"MÃ NGUỒN: tệp mới không có trong bản kê: {p}")
        elif p not in nguon:
            loi.append(f"MÃ NGUỒN: tệp trong bản kê không còn ở {a.ref}: {p}")
        elif nguon[p] != nguon_ke[p]:
            loi.append(f"MÃ NGUỒN: đổi nội dung: {p}")
    ma = ma_bo_luat(nguon)
    print(f"Mã nguồn ({a.ref}): {len(nguon)} tệp; mã băm bộ luật {ma}")
    if ma_ke and ma != ma_ke:
        loi.append(f"MÃ BĂM BỘ LUẬT khác: tính được {ma}, bản kê {ma_ke}")
    if not ma_ke:
        loi.append("bản kê không có dòng 'Mã băm bộ luật'")
    if subprocess.run(["git", "diff", "--quiet", a.ref, "--", *THU_MUC_MA], cwd=ROOT).returncode != 0:
        print("Cảnh báo: config/, sql/, src/ trên đĩa khác " + a.ref + " (đã sửa chưa commit); kết quả chỉ tính theo commit.")

    if (ROOT / a.silver).exists():
        sv = bam_silver(a.silver)
        for p in sorted(set(sv) | set(silver_ke)):
            if p not in silver_ke:
                loi.append(f"SILVER: tệp mới không có trong bản kê: {p}")
            elif p not in sv:
                loi.append(f"SILVER: tệp trong bản kê không còn: {p}")
            elif sv[p] != silver_ke[p]:
                loi.append(f"SILVER: khác số dòng/mã băm: {p}")
        print(f"Silver: {len(sv)} tệp Parquet, {sum(n for n, _ in sv.values())} dòng")
    else:
        print(f"Silver: không có thư mục {a.silver} trên máy này, bỏ qua (thư mục data/ không nằm trong kho).")

    d = ROOT / a.dump
    if dump_ke and d.exists():
        if d.stat().st_size != int(dump_ke[1]) or sha256_file(d) != dump_ke[2]:
            loi.append(f"DUMP: khác kích thước hoặc mã băm: {a.dump}")
        else:
            print(f"Dump: khớp ({d.stat().st_size} byte)")
    else:
        print("Dump: không có tệp sao lưu trên máy này, bỏ qua.")

    if loi:
        print(f"\nKHÔNG KHỚP ({len(loi)}):")
        for x in loi:
            print(" -", x)
        return 1
    print("\nKHỚP bản kê đóng băng.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

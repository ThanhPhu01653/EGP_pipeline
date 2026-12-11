# -*- coding: utf-8 -*-
"""So mô hình culture vi-VN (bản chính) với en-US (bản sao), cả hai đang mở trong Power BI Desktop. CHỈ ĐỌC.

Tự tìm cổng của từng Desktop theo culture của mô hình, rồi:
  1. chạy kiem_dap_an.py và do_o_tim.py trên từng bản;
  2. so thứ tự sắp xếp tên (tỉnh, nhóm hàng, loại hàng, hãng, đơn vị), số giá trị khác nhau của các cột chữ,
     đơn vị tính giá và số giá theo từng loại hàng, các chuỗi do FORMAT sinh ra.
Ghi vào reports/powerbi_culture/. Dùng:  python reports/powerbi_culture/so_truoc_sau.py [--bo-qua-cong-cu]
"""
import csv
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = ROOT / "powerbi" / "tools"
BAN = {"vi-VN": "truoc", "en-US": "sau"}

LAY_CONG = r"""
$ErrorActionPreference = 'SilentlyContinue'
Add-Type -Path (Join-Path $env:ProgramFiles 'Microsoft Power BI Desktop\bin\Microsoft.PowerBI.AdomdClient.dll')
foreach ($w in (Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Microsoft\Power BI Desktop\AnalysisServicesWorkspaces') -Directory)) {
    $f = Join-Path $w.FullName 'Data\msmdsrv.port.txt'
    if (-not (Test-Path $f)) { continue }
    $port = [int](((Get-Content $f -Encoding Unicode) -join '').Trim())
    try {
        $c = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$port")
        $c.Open(); $m = $c.CreateCommand(); $m.CommandText = 'SELECT [Culture] FROM $SYSTEM.TMSCHEMA_MODEL'
        $r = $m.ExecuteReader(); while ($r.Read()) { "$port $($r.GetValue(0))" }; $r.Close(); $c.Close()
    } catch {}
}
"""

DAX = {
    "sx_tinh": "EVALUATE VALUES ( dim_tinh[ten_tinh] ) ORDER BY dim_tinh[ten_tinh]",
    "sx_nhom_cap_1": "EVALUATE VALUES ( dim_nhom_hang[nhom_cap_1] ) ORDER BY dim_nhom_hang[nhom_cap_1]",
    "sx_loai_hang": "EVALUATE VALUES ( dim_loai_hang[Loại hàng hiển thị] ) ORDER BY dim_loai_hang[Loại hàng hiển thị]",
    "sx_hang": "EVALUATE VALUES ( dim_hang[ten_hien_thi] ) ORDER BY dim_hang[ten_hien_thi]",
    "sx_don_vi": "EVALUATE VALUES ( fact[base_unit] ) ORDER BY fact[base_unit]",
    "dem": 'EVALUATE ROW ( "ten_sp", DISTINCTCOUNT ( dim_san_pham[ten_hien_thi] ), "model", DISTINCTCOUNT ( dim_san_pham[model_goc] ), "hang", DISTINCTCOUNT ( dim_hang[ten_hien_thi] ), '
           '"don_vi", DISTINCTCOUNT ( fact[base_unit] ), "loai_hang", DISTINCTCOUNT ( dim_loai_hang[Loại hàng hiển thị] ), "nha_thau", DISTINCTCOUNT ( dim_nha_thau[ten_hien_thi] ), '
           '"don_vi_mua", DISTINCTCOUNT ( dim_don_vi_mua[ten_don_vi] ), "dong_fact", COUNTROWS ( fact ) )',
    "theo_loai": 'EVALUATE SUMMARIZECOLUMNS ( dim_loai_hang[ma_loai_hang], "du", [Đơn vị tính giá], "n", [Số lần trúng], "trung_vi", [Trung vị], "xu_huong", [Dòng chữ thay đổi 12 tháng], '
                 '"so_luong", [Dòng chữ số lượng lớn so với nhỏ] ) ORDER BY dim_loai_hang[ma_loai_hang]',
    "chu_format": 'EVALUATE ROW ( "tieu_de", [Dòng tiêu đề dữ liệu], "ty_le", [Dòng chữ tỷ lệ kiểm giá], "so_nghin", FORMAT ( [Tổng số dòng], "#,0" ), "thap_phan", FORMAT ( 1234567.5, "#,0.0" ) )',
}


def cong_theo_culture():
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", LAY_CONG], capture_output=True)
    out = {}
    for ln in r.stdout.decode("utf-8", "replace").splitlines():
        p = ln.split()
        if len(p) == 2 and p[1] in BAN:
            out[p[1]] = p[0]
    return out


def chay_dax(cong):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "q.dax"
        f.write_text("".join(f"// @khoi {k}\n{q}\n" for k, q in DAX.items()), encoding="utf-8")
        o = Path(tmp) / "r.json"
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(TOOLS / "adomd_chay.ps1"), "-DaxFile", str(f), "-OutFile", str(o)],
                       check=True, env=dict(os.environ, PBI_PORT=cong))
        res = json.loads(o.read_text(encoding="utf-8-sig"))
    for k, v in res.items():
        if "loi" in v:
            sys.exit(f"{k}: {v['loi'][:300]}")
    return res


def main():
    cong = cong_theo_culture()
    if set(cong) != set(BAN):
        sys.exit(f"Cần mở CẢ HAI Desktop (vi-VN và en-US). Đang thấy: {cong}")
    print("Cổng:", cong)
    if "--bo-qua-cong-cu" not in sys.argv:
        for cu, ten in BAN.items():
            env = dict(os.environ, PBI_PORT=cong[cu], PYTHONIOENCODING="utf-8")
            for lenh, ra in ((["kiem_dap_an.py", "--luu-json", str(HERE / f"kiem_{ten}.json")], f"kiem_{ten}.txt"),
                             (["do_o_tim.py", "--ra", str(HERE / f"o_tim_{ten}.csv")], f"o_tim_{ten}.txt")):
                r = subprocess.run([sys.executable, str(TOOLS / lenh[0])] + lenh[1:], capture_output=True, env=env, cwd=ROOT)
                txt = (r.stdout + r.stderr).decode("utf-8", "replace")
                (HERE / ra).write_text(txt, encoding="utf-8")
                print(f"[{ten}] {lenh[0]} thoát {r.returncode}")

    d = {ten: chay_dax(cong[cu]) for cu, ten in BAN.items()}
    print("\n== Thứ tự sắp xếp")
    for k in [x for x in DAX if x.startswith("sx_")]:
        a = [list(r.values())[0] for r in d["truoc"][k]["rows"]]
        b = [list(r.values())[0] for r in d["sau"][k]["rows"]]
        khac = sum(1 for x, y in zip(a, b) if x != y) + abs(len(a) - len(b))
        print(f"{k}: {len(a)} / {len(b)} giá trị, {khac} vị trí khác")
        with open(HERE / f"{k}.csv", "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["vị trí", "vi-VN (trước)", "en-US (sau)"])
            for i in range(max(len(a), len(b))):
                w.writerow([i + 1, a[i] if i < len(a) else "", b[i] if i < len(b) else ""])
    print("\n== Số giá trị khác nhau")
    for c, v in d["truoc"]["dem"]["rows"][0].items():
        s = d["sau"]["dem"]["rows"][0][c]
        print(f"{c}: {v} -> {s}" + ("" if v == s else "   <== ĐỔI"))
    print("\n== Theo loại hàng (đơn vị tính giá, số lần trúng, trung vị, hai dòng chữ)")
    a = {r["dim_loai_hang[ma_loai_hang]" if "dim_loai_hang[ma_loai_hang]" in r else "ma_loai_hang"]: r for r in d["truoc"]["theo_loai"]["rows"]}
    b = {r["dim_loai_hang[ma_loai_hang]" if "dim_loai_hang[ma_loai_hang]" in r else "ma_loai_hang"]: r for r in d["sau"]["theo_loai"]["rows"]}
    khac = [k for k in set(a) | set(b) if a.get(k) != b.get(k)]
    print(f"{len(a)} / {len(b)} loại hàng, {len(khac)} loại khác")
    for k in sorted(khac)[:10]:
        print("  ", k, a.get(k), "->", b.get(k))
    print("\n== Chuỗi do FORMAT")
    for c, v in d["truoc"]["chu_format"]["rows"][0].items():
        print(f"{c}: {v!r} -> {d['sau']['chu_format']['rows'][0][c]!r}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()

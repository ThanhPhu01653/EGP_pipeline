# Doc danh sach truy van DAX (JSON UTF-8: [{id, q}]), chay tung cau tren Power BI Desktop dang mo (ADOMD),
# ghi cot dau tien cua ket qua ra <OutDir>\<id>.txt (moi dong mot gia tri). Duoc do_o_tim.py goi; chi doc.
# File nay chi chua ky tu ASCII de PowerShell 5.1 doc dung khi khong co BOM.
param([string]$QFile, [string]$OutDir)
$ErrorActionPreference = 'Stop'
$bin = Join-Path $env:ProgramFiles 'Microsoft Power BI Desktop\bin'
[System.Reflection.Assembly]::LoadFrom((Join-Path $bin 'Microsoft.PowerBI.AdomdClient.dll')) | Out-Null
$port = $null
if ($env:PBI_PORT) { $port = [int]$env:PBI_PORT }
if (-not $port) { foreach ($w in (Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Microsoft\Power BI Desktop\AnalysisServicesWorkspaces') -Directory | Sort-Object LastWriteTime -Descending)) {
    $f = Join-Path $w.FullName 'Data\msmdsrv.port.txt'
    if (Test-Path $f) { $port = [int](((Get-Content $f -Encoding Unicode) -join '').Trim()); break }
} }
if (-not $port) { Write-Error 'Khong thay Power BI Desktop dang mo.' }
$items = [System.IO.File]::ReadAllText($QFile, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
$conn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$port")
$conn.Open()
try {
    foreach ($it in $items) {
        $cmd = $conn.CreateCommand()
        $cmd.CommandText = $it.q
        $cmd.CommandTimeout = 600
        $rd = $cmd.ExecuteReader()
        $sb = New-Object System.Text.StringBuilder
        while ($rd.Read()) { [void]$sb.Append([string]$rd.GetValue(0)); [void]$sb.Append("`n") }
        $rd.Close()
        [System.IO.File]::WriteAllText((Join-Path $OutDir ($it.id + '.txt')), $sb.ToString())
    }
} finally { $conn.Close() }

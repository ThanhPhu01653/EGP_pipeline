# Chay cac khoi DAX (// @khoi <ma>) cua mot file .dax tren Analysis Services cuc bo cua Power BI Desktop dang mo (ADOMD),
# ghi ket qua tung khoi ra JSON. Duoc powerbi/tools/kiem_dap_an.py goi; khong tu so sanh gi.
# Dung: powershell -NoProfile -ExecutionPolicy Bypass -File adomd_chay.ps1 -DaxFile <file.dax> -OutFile <ra.json> [-Chi "12a,12b"]
# File nay chi chua ky tu ASCII de PowerShell 5.1 doc dung khi khong co BOM.
param([string]$DaxFile, [string]$OutFile, [string]$Chi = "", [string]$Moc = "")
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Web.Extensions
$bin = Join-Path $env:ProgramFiles 'Microsoft Power BI Desktop\bin'
[System.Reflection.Assembly]::LoadFrom((Join-Path $bin 'Microsoft.PowerBI.AdomdClient.dll')) | Out-Null

# Cong cua mo hinh dang mo: msmdsrv.port.txt (UTF-16) trong thu muc lam viec moi nhat cua Desktop
$ws = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Microsoft\Power BI Desktop\AnalysisServicesWorkspaces') -Directory -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending
# Mo nhieu Desktop cung luc: dat bien moi truong PBI_PORT de chon dung mo hinh
$port = $null
if ($env:PBI_PORT) { $port = [int]$env:PBI_PORT; $ws = @() }
foreach ($w in $ws) {
    $f = Join-Path $w.FullName 'Data\msmdsrv.port.txt'
    if (Test-Path $f) { $port = [int](((Get-Content $f -Encoding Unicode) -join '').Trim()); break }
}
if (-not $port) { Write-Error 'Khong thay Power BI Desktop dang mo (khong co msmdsrv.port.txt). Mo file .pbip va Refresh truoc.' }

$text = [System.IO.File]::ReadAllText($DaxFile, [System.Text.Encoding]::UTF8)
$only = @()
if ($Chi -ne "") { $only = $Chi.Split(',') | ForEach-Object { $_.Trim() } }
$conn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$port")
$conn.Open()
$out = [ordered]@{}
# Gia lap ngay moc (-Moc YYYY-MM-DD): nap lai MOI measure cua mo hinh vao phan DEFINE cua tung truy van, rieng measure ngay moc doi thanh ngay gia lap.
# Chi ghi de ngay moc thi cac measure khac van dung ban goc trong mo hinh, nen phai dinh nghia lai ca day. Khong sua mo hinh.
$defs = ""
if ($Moc -ne "") {
    $p = $Moc.Split("-")
    $mocName = "Ng" + [char]0xE0 + "y m" + [char]0x1ED1 + "c d" + [char]0x1EEF + " li" + [char]0x1EC7 + "u"
    $c2 = $conn.CreateCommand()
    $c2.CommandText = 'SELECT [Name], [Expression] FROM $SYSTEM.TMSCHEMA_MEASURES'
    $r2 = $c2.ExecuteReader()
    $sbd = New-Object System.Text.StringBuilder
    [void]$sbd.Append("DEFINE`n")
    while ($r2.Read()) {
        $nm = [string]$r2.GetValue(0)
        $ex = [string]$r2.GetValue(1)
        if ($nm -eq $mocName) { $ex = "DATE ( " + [int]$p[0] + ", " + [int]$p[1] + ", " + [int]$p[2] + " )" }
        [void]$sbd.Append("MEASURE _Measures[" + $nm.Replace("]", "]]") + "] = " + $ex + "`n")
    }
    $r2.Close()
    $defs = $sbd.ToString()
}
try {
    foreach ($part in [regex]::Split($text, '(?m)^// @khoi ')) {
        if ($part -notmatch 'EVALUATE') { continue }
        $nl = $part.IndexOf("`n")
        $code = ($part.Substring(0, $nl).Trim() -split '\s+')[0]
        if ($only.Count -gt 0 -and ($only -notcontains $code)) { continue }
        $sw = [Diagnostics.Stopwatch]::StartNew()
        $entry = [ordered]@{}
        try {
            $cmd = $conn.CreateCommand()
            $text1 = $part.Substring($nl + 1)
            if ($Moc -ne "") { $text1 = $defs + $text1 }
            $cmd.CommandText = $text1
            $cmd.CommandTimeout = 600
            $rd = $cmd.ExecuteReader()
            $cols = @()
            for ($i = 0; $i -lt $rd.FieldCount; $i++) {
                $n = $rd.GetName($i)
                if ($n -match '\[(.*)\]\s*$') { $n = $Matches[1] }
                $cols += $n
            }
            $rows = New-Object System.Collections.ArrayList
            while ($rd.Read()) {
                $r = [ordered]@{}
                for ($i = 0; $i -lt $rd.FieldCount; $i++) {
                    $v = $rd.GetValue($i)
                    if ($v -is [System.DBNull]) { $v = $null }
                    elseif ($v -is [DateTime]) { $v = $v.ToString('yyyy-MM-dd') }
                    $r[$cols[$i]] = $v
                }
                [void]$rows.Add($r)
            }
            $rd.Close()
            $entry['cols'] = $cols
            $entry['rows'] = $rows
        } catch {
            $entry['loi'] = $_.Exception.Message
        }
        $entry['giay'] = [math]::Round($sw.Elapsed.TotalSeconds, 2)
        $out[$code] = $entry
    }
} finally { $conn.Close() }
# Ghi JSON bang ham tu viet (JavaScriptSerializer vuong doi tuong PowerShell)
$bs = [string][char]92
$dq = [string][char]34
function Esc([string]$s) {
    $sb = New-Object System.Text.StringBuilder
    foreach ($c in $s.ToCharArray()) {
        $i = [int]$c
        if ($i -eq 34) { [void]$sb.Append($bs + $dq) }
        elseif ($i -eq 92) { [void]$sb.Append($bs + $bs) }
        elseif ($i -eq 10) { [void]$sb.Append($bs + 'n') }
        elseif ($i -eq 13) { [void]$sb.Append($bs + 'r') }
        elseif ($i -eq 9) { [void]$sb.Append($bs + 't') }
        elseif ($i -lt 32) { [void]$sb.Append($bs + 'u' + $i.ToString('x4')) }
        else { [void]$sb.Append($c) }
    }
    return $sb.ToString()
}
function ToJson($v) {
    if ($null -eq $v) { return 'null' }
    if ($v -is [bool]) { if ($v) { return 'true' } else { return 'false' } }
    if ($v -is [string]) { return $dq + (Esc $v) + $dq }
    if ($v -is [System.Collections.IDictionary]) {
        $parts = @()
        foreach ($k in $v.Keys) { $parts += ($dq + (Esc ([string]$k)) + $dq + ':' + (ToJson $v[$k])) }
        return '{' + ($parts -join ',') + '}'
    }
    if ($v -is [System.Collections.IEnumerable]) {
        $parts = @()
        foreach ($x in $v) { $parts += (ToJson $x) }
        return '[' + ($parts -join ',') + ']'
    }
    if ($v -is [double] -or $v -is [single] -or $v -is [decimal]) { return ([double]$v).ToString('R', [System.Globalization.CultureInfo]::InvariantCulture) }
    if ($v -is [ValueType]) { return [System.Convert]::ToString($v, [System.Globalization.CultureInfo]::InvariantCulture) }
    return $dq + (Esc ([string]$v)) + $dq
}
[System.IO.File]::WriteAllText($OutFile, (ToJson $out), (New-Object System.Text.UTF8Encoding($false)))

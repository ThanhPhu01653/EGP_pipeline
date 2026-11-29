# Run the periodic pipeline (crawl -> Silver -> Gold). Called by Windows Task Scheduler; can also be run by hand.
# Does only this: cd to the repo root, call .venv\Scripts\python.exe src\run_pipeline.py with all arguments, return ITS exit code
# (0 = success; non-zero = failed step; 3 = another run holds data\pipeline.lock). All logic lives in src\run_pipeline.py.
# Kept ASCII-only on purpose: Windows PowerShell 5.1 reads a BOM-less .ps1 as ANSI.
# Example: .\scripts\run_pipeline.ps1 --skip-crawl --memory-limit 4GB --threads 4
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) {
    [Console]::Error.WriteLine("run_pipeline.ps1: missing $python (needs .venv in the repo root, Python 3.13.5; see docs/gold_setup.md)")
    exit 127
}
& $python (Join-Path $root "src\run_pipeline.py") @args
exit $LASTEXITCODE

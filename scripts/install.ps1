# One-time setup on Windows. Run in PowerShell from the fliprr folder:
#   powershell -ExecutionPolicy Bypass -File scripts\install.ps1
# Installs fliprr into .\.venv, then `fliprr setup` asks for your project folder,
# downloads the speech model, checks the Claude login, turns on autostart and starts it.
#   -NoSetup  only install (used by CI)
# Keep this file ASCII-only: Windows PowerShell 5.1 reads scripts as ANSI.
# Exit codes are checked by hand: "Stop" plus native stderr breaks PowerShell 5.1.
param([switch]$NoSetup)
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Fail($message) {
    Write-Host ""
    Write-Host $message -ForegroundColor Red
    exit 1
}

# Pick a Python 3.10+; prefer 3.12, which every dependency ships ready-made wheels for.
$python = $null
$pyArgs = @()
if (Get-Command py -ErrorAction SilentlyContinue) {
    foreach ($v in @("3.12", "3.13", "3.11", "3.10")) {
        & py "-$v" -c "import sys" *> $null
        if ($LASTEXITCODE -eq 0) { $python = "py"; $pyArgs = @("-$v"); break }
    }
}
if (-not $python -and (Get-Command python -ErrorAction SilentlyContinue)) {
    & python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" *> $null
    if ($LASTEXITCODE -eq 0) { $python = "python" }
}
if (-not $python) {
    Fail "Python 3.10+ not found. Install it, close and reopen PowerShell, run this again:`n  winget install -e --id Python.Python.3.12"
}
Write-Host "Using: $python $pyArgs"

& $python @pyArgs -m venv .venv
if ($LASTEXITCODE -ne 0 -or -not (Test-Path .\.venv\Scripts\python.exe)) { Fail "Could not create .venv" }
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -e .
if ($LASTEXITCODE -ne 0) { Fail "Installing packages failed (see the messages above)." }

# fliprr.bat runs fliprr commands from this folder, e.g.  .\fliprr.bat doctor
$bat = Join-Path $root "fliprr.bat"
Set-Content -Path $bat -Encoding ASCII -Value "@echo off`r`n`"%~dp0.venv\Scripts\python.exe`" -m fliprr %*`r`n"

if (-not $NoSetup) {
    & .\.venv\Scripts\python.exe -m fliprr setup
} else {
    Write-Host "Installed (setup skipped)."
}

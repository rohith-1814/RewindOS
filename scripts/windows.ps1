param([ValidateSet("Run","Test","Build")][string]$Mode="Run")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot)
function Invoke-Checked {
    param([string]$Command, [string[]]$Options)
    & $Command @Options
    if ($LASTEXITCODE -ne 0) { throw "$Command failed ($LASTEXITCODE)" }
}
if (!(Test-Path ".venv/Scripts/python.exe")) { Invoke-Checked py @("-3.12","-m","venv",".venv") }
$env:REWIND_PYTHON = (Resolve-Path ".venv/Scripts/python.exe").Path
Invoke-Checked $env:REWIND_PYTHON @("-m","pip","install","-r","engine/requirements.txt","pytest","cryptography","pyinstaller")
Invoke-Checked $env:REWIND_PYTHON @("-m","pytest","engine/tests","-q")
Invoke-Checked npm.cmd @("--prefix","desktop","ci")
Invoke-Checked npm.cmd @("--prefix","desktop","test")
if ($Mode -eq "Run") { Invoke-Checked npm.cmd @("--prefix","desktop","start"); exit 0 }
Invoke-Checked npm.cmd @("--prefix","desktop","run","build")
if ($Mode -eq "Build") {
    Invoke-Checked $env:REWIND_PYTHON @("-m","PyInstaller","--noconfirm","--paths",".","--onedir","--console","--name","rewind-engine","--collect-all","dateparser","--hidden-import","sqlalchemy.dialects.sqlite","--hidden-import","win32timezone","--exclude-module","sentence_transformers","--exclude-module","faiss","engine/main.py")
    Invoke-Checked $env:REWIND_PYTHON @("scripts/protocol_smoke.py","dist/rewind-engine/rewind-engine.exe")
    Invoke-Checked npm.cmd @("--prefix","desktop","run","package")
}

param(
    [string]$Python = 'python',
    [string]$ISCC = 'ISCC.exe'
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$Version = (Get-Content (Join-Path $root 'VERSION.txt') -Raw).Trim()
if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw 'VERSION.txt must contain a numeric major.minor.patch version.' }
if (-not (Test-Path (Join-Path $root 'app.py'))) { throw 'Missing app.py at the project root.' }
if (-not (Test-Path (Join-Path $PSScriptRoot 'webview2\msedgewebview2.exe'))) { throw 'Missing fixed-version WebView2 runtime in packaging\webview2. See BUILD.md.' }

& $Python (Join-Path $PSScriptRoot 'make-icon.py')
if ($LASTEXITCODE -ne 0) { throw 'Icon generation failed.' }
& $Python -m PyInstaller --noconfirm --clean --distpath (Join-Path $PSScriptRoot 'dist') --workpath (Join-Path $PSScriptRoot 'work') (Join-Path $PSScriptRoot 'flightfolio.spec')
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }
& $ISCC "/DAppVersion=$Version" (Join-Path $PSScriptRoot 'flightfolio.iss')
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup compilation failed.' }
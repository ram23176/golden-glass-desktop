<#
  Golden Glass Desktop — সম্পূর্ণ Build (EXE + Installer)
  চালানো (প্রজেক্ট ফোল্ডার থেকে):
      powershell -ExecutionPolicy Bypass -File scripts\build.ps1
  ধাপ:
      1) সব টেস্ট            (-SkipTests দিলে বাদ)
      2) আইকন ও Installer-এর ছবি তৈরি
      3) PyInstaller → dist\GoldenGlass\GoldenGlass.exe
      4) bundle যাচাই (সব পেজ/থিম/উইজেট শুধু bundle-এর QML দিয়ে)
      5) Inno Setup → dist\GoldenGlass-Setup.exe   (-NoInstaller দিলে বাদ)
      6) আকার ও SHA256 (dist\GoldenGlass-Setup.exe.sha256.txt)
  দরকার: .venv (requirements-dev.txt সহ), Inno Setup 6 (winget install JRSoftware.InnoSetup)
#>
param(
    [switch]$SkipTests,
    [switch]$NoInstaller
)

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Py = Join-Path $Root ".venv\Scripts\python.exe"
$Started = Get-Date

function Step([string]$n, [string]$text) {
    Write-Host ""
    Write-Host "[$n] $text" -ForegroundColor Yellow
}
function Assert-Ok([string]$what) {
    if ($LASTEXITCODE -ne 0) {
        Write-Host "✗ $what ব্যর্থ (exit $LASTEXITCODE) — Build থামানো হলো" -ForegroundColor Red
        exit 1
    }
}
function Find-Iscc {
    $candidates = @(
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
    )
    foreach ($c in $candidates) { if (Test-Path $c) { return $c } }
    $cmd = Get-Command ISCC.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $null
}

if (-not (Test-Path $Py)) {
    Write-Host "✗ .venv পাওয়া যায়নি। আগে চালান: python -m venv .venv ; .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt" -ForegroundColor Red
    exit 1
}

$Version = (& $Py -c "from app.core.app_info import APP_VERSION; print(APP_VERSION)").Trim()
Write-Host "Golden Glass Desktop v$Version — Build শুরু" -ForegroundColor Cyan

Step "1/6" "টেস্ট"
if ($SkipTests) {
    Write-Host "  (বাদ দেওয়া হলো — -SkipTests)"
} else {
    & $Py -m pytest -q -p no:cacheprovider
    Assert-Ok "টেস্ট"
}

Step "2/6" "আইকন ও Installer-এর ছবি"
& $Py scripts\make_assets.py
Assert-Ok "ছবি তৈরি"

Step "3/6" "PyInstaller (কয়েক মিনিট লাগতে পারে)"
& $Py -m PyInstaller --noconfirm --clean --log-level WARN --distpath dist --workpath build scripts\GoldenGlass.spec
Assert-Ok "PyInstaller"
$bundle = Join-Path $Root "dist\GoldenGlass"
$files = Get-ChildItem $bundle -Recurse -File
"  ✓ dist\GoldenGlass — {0:N0} MB, {1} ফাইল" -f (($files | Measure-Object Length -Sum).Sum / 1MB), $files.Count | Write-Host

Step "4/6" "bundle যাচাই"
& $Py scripts\validate_bundle.py
Assert-Ok "bundle যাচাই"

if ($NoInstaller) {
    Step "5/6" "Installer — বাদ (-NoInstaller)"
} else {
    Step "5/6" "Inno Setup → GoldenGlass-Setup.exe"
    $iscc = Find-Iscc
    if (-not $iscc) {
        Write-Host "✗ Inno Setup 6 পাওয়া যায়নি। ইনস্টল করুন: winget install JRSoftware.InnoSetup" -ForegroundColor Red
        exit 1
    }
    & $iscc /Q "/DAppVersion=$Version" installer\GoldenGlass.iss
    Assert-Ok "Inno Setup"

    Step "6/6" "ফলাফল"
    $setup = Join-Path $Root "dist\GoldenGlass-Setup.exe"
    $hash = (Get-FileHash $setup -Algorithm SHA256).Hash
    "$hash  GoldenGlass-Setup.exe" | Out-File -Encoding ascii "$setup.sha256.txt"
    "  ফাইল   : {0}" -f $setup | Write-Host
    "  আকার   : {0:N1} MB" -f ((Get-Item $setup).Length / 1MB) | Write-Host
    "  SHA256 : {0}" -f $hash | Write-Host
}

"`n✓ Build সম্পূর্ণ — সময় লেগেছে {0:N0} সেকেন্ড" -f ((Get-Date) - $Started).TotalSeconds | Write-Host -ForegroundColor Green
Write-Host "মনে রাখবেন: EXE ও Installer স্বাক্ষরবিহীন — SmartScreen সতর্কতা দেখাবে, Smart App Control চালু থাকলে চলবে না।"

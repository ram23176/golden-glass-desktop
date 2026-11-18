<#
  GitHub Actions-এর Release build (.github\workflows\release.yml এটি ধাপে ধাপে চালায়)।
  স্থানীয় build-এর জন্য scripts\build.ps1 ব্যবহার করুন — এটি নয়।

  ধাপ (-Stage):
    build      টেস্ট বাদে সব: ছবি → PyInstaller → bundle যাচাই।
               স্বাক্ষর বন্ধ:  সরাসরি Installer তৈরি (স্বাক্ষরহীন)।
               স্বাক্ষর চালু:  GoldenGlass.exe ও Uninstaller → dist\signing\to-sign\ (SignPath-এ পাঠানোর জন্য)
    installer  (শুধু স্বাক্ষর চালু) dist\signing\signed\ থেকে স্বাক্ষরিত ফাইল বসিয়ে Installer তৈরি
               → dist\signing\setup\GoldenGlass-Setup.exe (SignPath-এ পাঠানোর জন্য)
    finalize   চূড়ান্ত Installer → dist\release\ + SHA256

  স্বাক্ষর চালু কি না: পরিবেশ চলক GG_SIGN = "true"
#>
param(
    [Parameter(Mandatory = $true)][ValidateSet("build", "installer", "finalize")][string]$Stage
)

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Sign = $env:GG_SIGN -eq "true"
$Py = if ($env:GG_PYTHON) { $env:GG_PYTHON } else { "python" }
$Hook = Join-Path $Root "scripts\inno_signhook.ps1"
$Signing = Join-Path $Root "dist\signing"

function Assert-Ok([string]$what) {
    if ($LASTEXITCODE -ne 0) { Write-Host "✗ $what ব্যর্থ (exit $LASTEXITCODE)"; exit 1 }
}
function Find-Iscc {
    foreach ($c in @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
                     "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe")) {
        if (Test-Path $c) { return $c }
    }
    throw "Inno Setup 6 (ISCC.exe) পাওয়া যায়নি"
}
function Invoke-Iscc([string[]]$extra) {
    $iscc = Find-Iscc
    $version = (& $Py -c "from app.core.app_info import APP_VERSION; print(APP_VERSION)").Trim()
    & $iscc /Q "/DAppVersion=$version" @extra installer\GoldenGlass.iss | Out-Host
    return $LASTEXITCODE
}
# Inno-র Sign Tool কমান্ড — $q মানে কোটেশন চিহ্ন (পাথে স্পেস থাকলেও কাজ করে), $f মানে স্বাক্ষরের ফাইল
function SignToolArg([string]$mode) {
    return "/Sgg=powershell.exe -NoProfile -ExecutionPolicy Bypass -File `$q$Hook`$q $mode `$f"
}

switch ($Stage) {
    "build" {
        & $Py scripts\make_assets.py; Assert-Ok "ছবি তৈরি"
        & $Py -m PyInstaller --noconfirm --clean --log-level WARN --distpath dist --workpath build scripts\GoldenGlass.spec
        Assert-Ok "PyInstaller"
        & $Py scripts\validate_bundle.py; Assert-Ok "bundle যাচাই"

        if (-not $Sign) {
            $code = Invoke-Iscc @(); if ($code -ne 0) { Write-Host "✗ Inno Setup ব্যর্থ"; exit 1 }
            Write-Host "✓ স্বাক্ষরহীন Installer তৈরি (GG_SIGN চালু নয়)"
            exit 0
        }
        if (Test-Path $Signing) { Remove-Item $Signing -Recurse -Force }
        New-Item -ItemType Directory -Force "$Signing\to-sign" | Out-Null
        Copy-Item "dist\GoldenGlass\GoldenGlass.exe" "$Signing\to-sign\GoldenGlass.exe"
        Write-Host "Uninstaller বের করা হচ্ছে (ISCC-এর 'does not have a digital signature' বার্তা প্রত্যাশিত)…"
        $null = Invoke-Iscc @((SignToolArg "grab"), "/DSignHook")
        if (-not (Test-Path "$Signing\to-sign\uninst.exe")) { Write-Host "✗ Uninstaller বের করা যায়নি"; exit 1 }
        Write-Host "✓ স্বাক্ষরের জন্য প্রস্তুত: $Signing\to-sign (GoldenGlass.exe, uninst.exe)"
    }
    "installer" {
        foreach ($f in "GoldenGlass.exe", "uninst.exe") {
            $p = "$Signing\signed\$f"
            if (-not (Test-Path $p)) { Write-Host "✗ স্বাক্ষরিত ফাইল নেই: $p"; exit 1 }
            if ((Get-AuthenticodeSignature $p).SignerCertificate -eq $null) { Write-Host "✗ স্বাক্ষর নেই: $p"; exit 1 }
        }
        Copy-Item "$Signing\signed\GoldenGlass.exe" "dist\GoldenGlass\GoldenGlass.exe" -Force
        $code = Invoke-Iscc @((SignToolArg "put"), "/DSignHook")
        if ($code -ne 0) { Write-Host "✗ Inno Setup (২য় compile) ব্যর্থ"; exit 1 }
        New-Item -ItemType Directory -Force "$Signing\setup" | Out-Null
        Move-Item "dist\GoldenGlass-Setup.exe" "$Signing\setup\GoldenGlass-Setup.exe" -Force
        Write-Host "✓ Installer তৈরি (ভেতরের EXE ও Uninstaller স্বাক্ষরিত) → $Signing\setup"
    }
    "finalize" {
        $setup = if ($Sign) { "$Signing\setup-signed\GoldenGlass-Setup.exe" } else { "dist\GoldenGlass-Setup.exe" }
        if (-not (Test-Path $setup)) { Write-Host "✗ Installer পাওয়া যায়নি: $setup"; exit 1 }
        if ($Sign -and (Get-AuthenticodeSignature $setup).SignerCertificate -eq $null) { Write-Host "✗ Installer-এ স্বাক্ষর নেই"; exit 1 }
        New-Item -ItemType Directory -Force "dist\release" | Out-Null
        Copy-Item $setup "dist\release\GoldenGlass-Setup.exe" -Force
        $hash = (Get-FileHash "dist\release\GoldenGlass-Setup.exe" -Algorithm SHA256).Hash
        "$hash  GoldenGlass-Setup.exe" | Out-File -Encoding ascii "dist\release\GoldenGlass-Setup.exe.sha256.txt"
        Write-Host "✓ dist\release\GoldenGlass-Setup.exe  SHA256 $hash"
    }
}

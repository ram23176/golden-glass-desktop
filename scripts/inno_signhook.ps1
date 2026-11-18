<#
  Inno Setup-এর "Sign Tool" হিসেবে ISCC এটি ডাকে — শুধু CI-তে (scripts\ci_release.ps1), স্বাক্ষর চালু থাকলে।

  সমস্যা: Inno Setup ইনস্টলের সময় unins000.exe (Uninstaller) তৈরি করে। এটি স্বাক্ষরিত না হলে
  Smart App Control আনইনস্টল আটকে দেয়। ISCC compile-এর মাঝখানে Uninstaller-এ স্বাক্ষর চায়,
  কিন্তু SignPath-এ স্বাক্ষর হয় আলাদা ধাপে (মানুষের অনুমোদনসহ)। তাই দুবার compile:

    grab  (১ম compile) → Uninstaller-টি dist\signing\to-sign\uninst.exe-এ কপি করে।
                          ISCC এরপর "file does not have a digital signature" বলে থামে — এটি প্রত্যাশিত।
    put   (২য় compile) → SignPath-এ স্বাক্ষরিত dist\signing\signed\uninst.exe দিয়ে ফাইলটি বদলে দেয়।

  Setup.exe নিজে এখানে স্বাক্ষরিত হয় না (ISCC সেটি যাচাইও করে না) — পরে SignPath আলাদাভাবে করে।
#>
param(
    [Parameter(Mandatory = $true)][ValidateSet("grab", "put")][string]$Mode,
    [Parameter(Mandatory = $true)][string]$File
)

$Root = Split-Path -Parent $PSScriptRoot
$ToSign = Join-Path $Root "dist\signing\to-sign"
$Signed = Join-Path $Root "dist\signing\signed"
$name = Split-Path $File -Leaf

if ($name -notlike "uninst*.e32*") {
    Write-Host "[signhook] $name — বাদ (Setup.exe পরে SignPath-এ স্বাক্ষরিত হবে)"
    exit 0
}

if ($Mode -eq "grab") {
    New-Item -ItemType Directory -Force $ToSign | Out-Null
    Copy-Item -LiteralPath $File -Destination (Join-Path $ToSign "uninst.exe") -Force
    Write-Host "[signhook] Uninstaller কপি হয়েছে → $ToSign\uninst.exe (এখন ISCC থামবে — প্রত্যাশিত)"
    exit 0
}

$src = Join-Path $Signed "uninst.exe"
if (-not (Test-Path $src)) {
    Write-Host "[signhook] স্বাক্ষরিত Uninstaller পাওয়া যায়নি: $src"
    exit 1
}
Copy-Item -LiteralPath $src -Destination $File -Force
Write-Host "[signhook] স্বাক্ষরিত Uninstaller বসানো হয়েছে"
exit 0

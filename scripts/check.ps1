# Golden Glass Desktop — সব স্বয়ংক্রিয় পরীক্ষা একসঙ্গে
#
# ব্যবহার (VS Code Terminal, প্রজেক্ট ফোল্ডার থেকে):
#     powershell -ExecutionPolicy Bypass -File scripts\check.ps1
#
# যা চালায়:
#   ১. pyflakes  — Python কোডে ব্যবহারহীন import / অসংজ্ঞায়িত নাম
#   ২. qmllint   — QML ফাইলের ভুল property / type
#   ৩. pytest    — সব টেস্ট (coverage সহ)
# কোনো ধাপ ব্যর্থ হলে স্ক্রিপ্ট থেমে যায় এবং exit code 1 দেয়।

$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
$py = ".\.venv\Scripts\python.exe"

if (-not (Test-Path $py)) {
    Write-Host "✗ .venv পাওয়া যায়নি — আগে README-র 'প্রথমবার সেটআপ' অংশ অনুসরণ করুন।" -ForegroundColor Red
    exit 1
}

function Step($title) { Write-Host "`n=== $title ===" -ForegroundColor Yellow }

Step "১/৩  pyflakes (Python)"
& $py -m pyflakes main.py app tests
if ($LASTEXITCODE -ne 0) { Write-Host "✗ pyflakes সমস্যা পেয়েছে" -ForegroundColor Red; exit 1 }
Write-Host "✓ কোনো সমস্যা নেই" -ForegroundColor Green

Step "২/৩  qmllint (QML)"
$qmllint = ".venv\Lib\site-packages\PySide6\qmllint.exe"
$qmlFiles = Get-ChildItem ui -Recurse -Filter *.qml | ForEach-Object { $_.FullName }
# App, Themes ইত্যাদি Python থেকে আসে — qmllint সেগুলো চেনে না, তাই সেই সতর্কতা বন্ধ
$out = & $qmllint --unqualified disable --import disable --compiler disable `
        -I ".venv\Lib\site-packages\PySide6\qml" $qmlFiles 2>&1 | Out-String
if ($out.Trim()) { Write-Host $out; Write-Host "✗ qmllint সমস্যা পেয়েছে" -ForegroundColor Red; exit 1 }
Write-Host "✓ $($qmlFiles.Count)টি QML ফাইলে কোনো সমস্যা নেই" -ForegroundColor Green

Step "৩/৩  pytest + coverage"
& $py -m coverage run --source=app,main -m pytest -q
if ($LASTEXITCODE -ne 0) { Write-Host "✗ কিছু টেস্ট ব্যর্থ" -ForegroundColor Red; exit 1 }
& $py -m coverage report --skip-empty | Select-String "TOTAL"

Write-Host "`n✓ সব পরীক্ষা সফল" -ForegroundColor Green

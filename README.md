# 🖥️ Golden Glass Desktop

সম্পূর্ণ বিনামূল্যের, 3D Golden Glassmorphism ডিজাইনের Windows Desktop Customization Software।
**ভার্সন 1.0.0 · Free Edition · Windows 10/11 (64-bit)**

ওপেন সোর্স — [MIT License](LICENSE) · [তৃতীয় পক্ষের লাইসেন্স](THIRD_PARTY_NOTICES.md) ·
[Code signing policy](CODE_SIGNING_POLICY.md) · গোপনীয়তা: অ্যাপ কোনো তথ্য ইন্টারনেটে পাঠায় না।

## 🔏 Code signing

Free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by
[SignPath Foundation](https://signpath.org/) — see the [Code signing policy](CODE_SIGNING_POLICY.md).

> **বর্তমান অবস্থা:** SignPath Foundation-এ আবেদন এখনো অনুমোদিত হয়নি, তাই এখনকার রিলিজ **স্বাক্ষরহীন**।
> অনুমোদনের পর GitHub Actions (`.github/workflows/release.yml`) নিজে থেকেই `GoldenGlass.exe`, Uninstaller ও
> `GoldenGlass-Setup.exe`-এ স্বাক্ষর দেবে; প্রকাশকের নাম দেখাবে **SignPath Foundation**।

---

## 📋 অগ্রগতি

| Phase | বিষয় | অবস্থা |
|---|---|---|
| 1 | Project Setup | ✅ সম্পন্ন |
| 2 | Golden Glass Dashboard | ✅ সম্পন্ন (Phase 1-এর সঙ্গে) |
| 3 | Wallpaper Manager + ৫ মিনিটের Auto Changer + System Tray | ✅ সম্পন্ন |
| 4 | Folder Color Manager + Explorer Right-click মেনু | ✅ সম্পন্ন |
| 5 | Drive Monitor + File Explorer ড্রাইভ আইকন | ✅ সম্পন্ন |
| 6 | Theme Manager + Appearance | ✅ সম্পন্ন |
| 7 | Desktop Widgets | ✅ সম্পন্ন |
| 8 | Settings, Startup, System Tray, Backup/Restore | ✅ সম্পন্ন |
| 9 | Testing (UI, Functional, Performance, Error handling) | ✅ সম্পন্ন — বিস্তারিত [TESTING.md](TESTING.md) |
| 10 | EXE + `GoldenGlass-Setup.exe` (PyInstaller + Inno Setup) | ✅ তৈরি হয় — ⚠️ Smart App Control-এর কারণে এই PC-তে চালিয়ে দেখা যায়নি ([নিচে দেখুন](#-exe-ও-installer-তৈরি-phase-10)) |

---

## 🛠️ যা যা ইনস্টল করতে হবে

1. **Python 3.11 বা নতুন** (64-bit) — https://www.python.org/downloads/
   ইনস্টলের সময় **"Add python.exe to PATH"** টিক দিন।
2. **VS Code** — https://code.visualstudio.com/
3. VS Code Extension: **Python** (Microsoft)। QML ফাইলে রঙিন সিনট্যাক্সের জন্য Extensions-এ "Qt Qml" খুঁজে ইনস্টল করতে পারেন (ঐচ্ছিক)।
4. **Inno Setup 6** — শুধু Installer বানানোর সময় লাগে: `winget install JRSoftware.InnoSetup`

---

## 🚀 প্রথমবার সেটআপ (VS Code Terminal-এ)

VS Code-এ `File → Open Folder` দিয়ে এই প্রজেক্ট ফোল্ডারটি খুলুন, তারপর `` Ctrl+` `` চেপে Terminal খুলুন:

```powershell
# ১. Virtual environment তৈরি (প্রজেক্টের নিজস্ব আলাদা Python)
python -m venv .venv

# ২. প্রয়োজনীয় প্যাকেজ ইনস্টল
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

> 💡 সবসময় `python -m pip` লিখুন, শুধু `pip` নয়। কিছু কম্পিউটারে (Application Control / Smart App Control চালু থাকলে)
> `pip.exe` ব্লক থাকে, কিন্তু `python -m pip` ঠিকই কাজ করে।

## ▶️ চালানো

```powershell
.\.venv\Scripts\python.exe main.py
```

অথবা VS Code-এ **F5** চাপুন ("Golden Glass Desktop চালান" কনফিগারেশন আগে থেকেই দেওয়া আছে)।

## 🧪 টেস্ট

সব পরীক্ষা একসঙ্গে (pyflakes + qmllint + pytest + coverage):
```powershell
powershell -ExecutionPolicy Bypass -File scripts\check.ps1
```

শুধু টেস্ট:
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

১৪৬টি টেস্ট যা যাচাই করে (সংক্ষেপে):
- ডেটাবেস Migration, সেটিংস সংরক্ষণ, নষ্ট ডেটাবেস থেকে উদ্ধার
- সব পেজ × ২ ভাষা × ২ মোড × ৭ থিম × পারফরম্যান্স মোড — কোনো QML warning নয়
- ওয়ালপেপার লাইব্রেরি, ইমপোর্ট, অটো চেঞ্জার; ফোল্ডারের রং ও Restore (আসল Windows API, অস্থায়ী ফোল্ডারে)
- ড্রাইভ শনাক্তকরণ ও Explorer আইকন; থিম, Import/Export; উইজেট; ব্যাকআপ/রিস্টোর; স্টার্টআপ
- নিরাপত্তা: zip slip, ক্ষতিকর থিম ফাইল, পাথ ট্রিক, সুরক্ষিত ফোল্ডার

টেস্ট কখনো আপনার আসল ফোল্ডার, ওয়ালপেপার বা স্টার্টআপ সেটিং বদলায় না (অস্থায়ী ফোল্ডার ও পরীক্ষামূলক নাম ব্যবহার করে)।
**পূর্ণ টেস্ট রিপোর্ট, পারফরম্যান্স সংখ্যা ও আপনার হাতে-কলমে পরীক্ষার তালিকা: [TESTING.md](TESTING.md)**

---

## 🕉️ ওয়ালপেপার ম্যানেজার ব্যবহার

**ছবি যোগ করার ৩টি উপায়**
1. গ্যালারিতে **"ছবি যোগ করুন"** → ক্যাটাগরি বেছে নিন → ছবি নির্বাচন করুন (একসঙ্গে অনেকগুলো নেওয়া যায়)।
2. File Explorer থেকে ছবি বা পুরো ফোল্ডার গ্যালারিতে **টেনে এনে ছেড়ে দিন** (Drag & Drop)।
3. (ডেভেলপারদের জন্য) `assets/wallpapers/<ক্যাটাগরি>/` ফোল্ডারে ছবি রাখুন — এগুলো Installer-এর সঙ্গে যাবে, তাই **শুধু লাইসেন্স থাকা ছবি** রাখুন।

সমর্থিত ফরম্যাট: JPG, PNG, BMP (সরাসরি), WEBP/JFIF/TIFF (উচ্চমানের JPG-তে রূপান্তর হয়)। একই ছবি দুবার যোগ হয় না।

**রেজোলিউশন লেবেল** সবসময় ছবির আসল পিক্সেল দেখে দেওয়া হয়:
4K ≥ 3840×2160 · 2K ≥ 2560×1440 · Full HD ≥ 1920×1080 · HD ≥ 1280×720 · এর নিচে "নিম্ন রেজোলিউশন"।
ছবি আপনার স্ক্রিনের চেয়ে ছোট হলে বিস্তারিত প্যানেলে সতর্কতা দেখায়।

**স্বয়ংক্রিয় পরিবর্তন (Auto Changer)** — ডান প্যানেলে:
- চালু/বন্ধ সুইচ (প্রথমবার বন্ধ থাকে — আপনার অনুমতি ছাড়া ওয়ালপেপার বদলায় না)
- সময়: ১, **৫ (ডিফল্ট)**, ১০, ১৫, ৩০ মিনিট, ১ ঘণ্টা, অথবা কাস্টম (১–১৪৪০ মিনিট)
- ⏮ আগের · ⏯ Pause/Resume · ⏭ পরবর্তী · 🔀 এলোমেলো
- ক্রমানুসারে / এলোমেলো, শুধু প্রিয় ছবি, নির্দিষ্ট ক্যাটাগরি থেকে
- ছবি বসানোর ধরন: Fill / Fit / Stretch / Center / Span / Tile
- একাধিক মনিটর থাকলে: সব মনিটরে একই ছবি, অথবা প্রতিটিতে আলাদা ছবি

**উইন্ডো বন্ধ করলে** অ্যাপ System Tray-তে (ঘড়ির পাশে) চলতে থাকে, তাই অটো ওয়ালপেপার থামে না।
Tray আইকনে Right-click → পরবর্তী ওয়ালপেপার / Pause / **সম্পূর্ণ বন্ধ করুন (Exit)**।
এটি না চাইলে সেটিংস → "System Tray-তে রাখুন" বন্ধ করুন।

> ⚠️ Windows Settings-এ "Slideshow" বা "Windows Spotlight" চালু থাকলে, এই অ্যাপ ওয়ালপেপার সেট করলে সেটি বন্ধ হয়ে যায় — এটি Windows-এর স্বাভাবিক আচরণ।

---

## 📁 ফোল্ডার কালার ব্যবহার

1. **"ফোল্ডার যোগ করুন"** চাপুন, অথবা File Explorer থেকে এক বা একাধিক ফোল্ডার পেজে টেনে আনুন।
2. রং বাছুন: সোনালি, নীল, সবুজ, হলুদ, কমলা, লাল, গোলাপি, বেগুনি, কালো, সাদা — অথবা
   **নিজের রং…** (যেকোনো রং; "প্রিয়তে রাখুন" দিয়ে পরে আবার ব্যবহারের জন্য রাখা যায়) বা **নিজের ছবি…** (PNG/JPG/ICO)।
3. নিচের **"রং প্রয়োগ করুন"** চাপুন। "এখন → পরে" প্রিভিউতে আগের ও নতুন আইকন দেখা যায়।
4. আগের অবস্থায় ফেরাতে: নির্বাচিত ফোল্ডারে **"আসল আইকন ফেরান"**, ডানের তালিকায় **"ফেরান"**, বা **"সব ফেরান"**।

**Explorer-এর Right-click মেনু:** পেজের ডানদিকের সুইচ চালু করলে যেকোনো ফোল্ডারে Right-click করে
সরাসরি রং বদলানো যায় (অ্যাপ খোলা না থাকলেও, উইন্ডো ছাড়াই)।
Windows 11-এ এটি **"Show more options"** (বা Shift+F10)-এর ভেতরে থাকে — Windows 11-এর নতুন
ছোট মেনুতে যোগ করতে MSIX প্যাকেজ ও ডিজিটাল সিগনেচার লাগে, যা এই Free সংস্করণে নেই।

**কীভাবে কাজ করে (নিরাপত্তা):**
- ফোল্ডারের ভেতরে একটি লুকানো `desktop.ini` ও `GoldenGlass-<রং>-xxxx.ico` রাখা হয় — Windows-এর নিজস্ব পদ্ধতি
  (`SHGetSetFolderCustomSettings` API)। কোনো System File বা DLL বদলানো হয় না।
- আগের অবস্থা (আগের আইকন, ফোল্ডারের attribute) ডেটাবেসে রাখা থাকে, তাই Restore করলে হুবহু ফিরে আসে।
  ফোল্ডারে আগে থেকে `desktop.ini` থাকলে (যেমন Documents) তার অন্য লাইনগুলো অক্ষত থাকে।
- আইকনের পাথ আপেক্ষিক, তাই ফোল্ডার সরালে বা নাম বদলালেও রং থাকে।
- নিরাপত্তার জন্য Windows, Program Files, ProgramData ফোল্ডার এবং পুরো ড্রাইভ (যেমন `C:\`) বদলানো যায় না।
- Right-click মেনু শুধু আপনার নিজের রেজিস্ট্রি অংশে (`HKEY_CURRENT_USER`) লেখা হয়; সুইচ বন্ধ করলে পুরোপুরি মুছে যায়।

> 💡 **আনইনস্টলের সময়** Uninstaller নিজেই Right-click মেনু সরায় ও ড্রাইভ আইকন ফেরায়, আর জিজ্ঞেস করে
> ফোল্ডারের রং ফেরাবে কি না (ডিফল্ট "না")। "না" বললেও কোনো ক্ষতি নেই — রং করা ফোল্ডারগুলো রঙিনই থাকবে,
> কারণ আইকন ফোল্ডারের ভেতরেই রাখা।

---

## 💾 ড্রাইভ মনিটর ব্যবহার

এখানে **দুটি আলাদা ফিচার** আছে:

**১. অ্যাপের নিজস্ব Drive Monitor** (শুধু Golden Glass-এর ভেতরে)
- সব ড্রাইভ নিজে থেকে শনাক্ত হয় — USB লাগালে কয়েক সেকেন্ডে কার্ড আসে ও বার্তা দেখায়।
- প্রতিটি কার্ডে: নাম ও অক্ষর, ধরন (SSD / HDD / External USB / SD কার্ড / নেটওয়ার্ক / CD), File System, মডেল,
  ব্যবহৃত / ফাঁকা / মোট, শতাংশ, আর রঙিন স্টোরেজ বার। জায়গা কম হলে লাল "জায়গা কম!" চিহ্ন।
- পেজ খোলা থাকলে প্রতি ৩ সেকেন্ডে, বন্ধ থাকলে প্রতি ১ মিনিটে হালনাগাদ হয় (CPU বাঁচাতে)।
- **স্বয়ংক্রিয় রং** (ফাঁকা জায়গা অনুযায়ী): ৫০–১০০% 🟢 · ২০–৪৯% 🟡 · ১০–১৯% 🟠 · ০–৯% 🔴।
  ডানের "রঙের নিয়ম"-এ যেকোনো রঙে ক্লিক করে নিজের রং দেওয়া যায়; "ডিফল্ট রং" দিয়ে আগের মতো।
- কোনো একটি ড্রাইভের বারে নিজের পছন্দের রং: কার্ডের **"বারের রং"** বাটন।

**২. File Explorer-এর আসল ড্রাইভ আইকন** (Windows-এর "This PC"-তে দেখা যায়)
- কার্ডের **"Explorer আইকন"** বাটন → "স্বয়ংক্রিয়" (ফাঁকা জায়গা অনুযায়ী রং; জায়গা কমলে/বাড়লে অ্যাপ নিজেই
  আইকন বদলায়), "নির্দিষ্ট রং", অথবা "Windows-এর আসল আইকন"।
- শুধু আপনার অ্যাকাউন্টের রেজিস্ট্রিতে (`HKEY_CURRENT_USER\Software\Classes\Applications\Explorer.exe\Drives`)
  লেখা হয় — Administrator লাগে না, System File বদলায় না। আইকন ফাইল থাকে ডেটা ফোল্ডারের `drive_icons\`-এ।
- আগে থেকে অন্য কোনো কাস্টম আইকন থাকলে সেটি মনে রাখা হয় এবং ফেরালে হুবহু ফিরে আসে।
- "সব আসল আইকন ফেরান" দিয়ে একসঙ্গে সব ড্রাইভ আগের মতো।

> 💡 ড্রাইভের রং/আইকন অক্ষর (C:, D: …) অনুযায়ী মনে রাখা হয়। একটি USB ড্রাইভ পরেরবার অন্য অক্ষর পেলে
> (যেমন E: থেকে F:) তার জন্য আবার রং বেছে নিতে হবে।

---

## 🎨 থিম ও অ্যাপিয়ারেন্স

**থিম ম্যানেজার** — ৭টি তৈরি থিম: Golden Glass, Royal Purple, Ocean Blue, Emerald Green, Rose Pink,
Dark Glass, Light Glass। প্রতিটি কার্ডে ছোট নমুনা ছবি থাকে।
- **প্রিভিউ:** কার্ডে ক্লিক বা "প্রিভিউ" চাপলে পুরো অ্যাপ সেই থিমে দেখায়, নিচে একটি বার আসে —
  অন্য পেজে গিয়েও দেখে নেওয়া যায়। "প্রয়োগ" না চাপলে কিছুই সংরক্ষিত হয় না; "বাতিল" করলে আগের থিম।
- **কাস্টম থিম:** যেকোনো থিমে "কপি করে কাস্টমাইজ" → ডানের এডিটরে ৮টি রং (পটভূমি, কার্ড, প্রধান রং,
  দ্বিতীয় রং, বর্ডার, গ্লো, বাটন, লেখা) ও মূল মোড (ডার্ক/লাইট) বদলান → "সংরক্ষণ ও প্রয়োগ"।
- **Import / Export:** থিম `.json` ফাইলে সংরক্ষণ করে অন্যকে দেওয়া যায়; Import করলে নতুন কাস্টম থিম হিসেবে
  যোগ হয় (ভুল বা ক্ষতিকর মান যাচাই করে বাদ দেওয়া হয়)।
- যেকোনো থিম হেডারের 🌙/☀️ বাটনে ডার্ক ও লাইট দুই মোডেই কাজ করে।
- উইন্ডোর Windows 11 বর্ডার ও System Tray মেনুর রংও থিমের সঙ্গে বদলায়।

**অ্যাপিয়ারেন্স** (সব থিমে প্রযোজ্য): কার্ডের অস্বচ্ছতা, কোণার গোলাই, গ্লো-এর তীব্রতা, অ্যানিমেশন
চালু/বন্ধ ও গতি, পটভূমির ব্লার, পটভূমিতে ওয়ালপেপার। স্লাইডার নাড়ালেই সঙ্গে সঙ্গে দেখা যায় ও সংরক্ষিত হয়;
"ডিফল্টে ফেরান" দিয়ে আগের মতো।

> ⚠️ এই থিমগুলো **শুধু Golden Glass অ্যাপের** রং বদলায়। Windows-এর Taskbar, Start Menu ও File Explorer-এর
> রং Windows Settings → Personalization → Colors থেকে বদলাতে হয় (থিম পেজের বাটন দিয়ে সেটি সরাসরি খোলা যায়)।

---

## 🪟 ডেস্কটপ উইজেট

অ্যাপের **"ডেস্কটপ উইজেট"** পেজে তিনটি উইজেট — প্রতিটি আলাদাভাবে চালু/বন্ধ করা যায়, পাশে লাইভ প্রিভিউ:
- **ঘড়ি:** ডিজিটাল সময়, দিন ও তারিখ (বাংলায় বাংলা সংখ্যা); ১২/২৪ ঘণ্টা, সেকেন্ড, তারিখ দেখানো/লুকানো।
- **সিস্টেম মনিটর:** CPU, RAM, ডিস্ক, ব্যাটারি, নেটওয়ার্কের গতি — কোনগুলো দেখাবে বেছে নেওয়া যায়।
- **শর্টকাট:** এই কম্পিউটারে পাওয়া জনপ্রিয় সফটওয়্যার (VS Code, Chrome, Edge, Terminal, File Explorer,
  ক্যালকুলেটর, Notepad, টাস্ক ম্যানেজার, Windows সেটিংস) এক ক্লিকে যোগ; নিজের সফটওয়্যার/ফাইল/ফোল্ডারও
  যোগ করা যায় (সর্বোচ্চ ১২টি)। উইজেটে ক্লিক করলে খোলে।

প্রতিটি উইজেটে: টেনে সরানো, নিচের ডান কোণা টেনে আকার বদলানো, পটভূমির স্বচ্ছতা, থিমের রং বা নিজের রং,
Always on Top, জায়গা লক, জায়গা রিসেট। জায়গা ও আকার নিজে থেকেই সংরক্ষিত হয়। উইজেটে মাউস রাখলে
লক / Always on Top / সেটিংস / লুকানোর ছোট বাটন আসে।

**কাজে বাধা না দেওয়ার ব্যবস্থা:**
- Taskbar ও Alt+Tab-এ উইজেট দেখা যায় না।
- Always on Top বন্ধ থাকলে (ডিফল্ট) উইজেট অন্য সব উইন্ডোর পেছনে, ডেস্কটপের ওপর থাকে।
- উইজেটে ক্লিক করলেও আপনার চলমান প্রোগ্রামের Focus সরে না।
- সব উইজেট বন্ধ ও মূল উইন্ডো লুকানো থাকলে সিস্টেম তথ্য সংগ্রহও বন্ধ থাকে (CPU বাঁচে)।
- কোনো মনিটর খুলে ফেললে সেখানে থাকা উইজেট পরের বার প্রধান স্ক্রিনে চলে আসে।

> ⚠️ উইজেট দেখা যায় যতক্ষণ অ্যাপ চালু থাকে (Tray-তে থাকলেও)। Tray থেকে Exit করলে উইজেটও বন্ধ হয়।
> Windows চালু হলেই উইজেট চাইলে সেটিংস → "Windows-এর সঙ্গে চালু" দিন।

---

## ⚙️ সেটিংস, স্টার্টআপ ও ব্যাকআপ

**সেটিংস পেজ** (সব সেটিং এক জায়গায়, সঙ্গে সঙ্গে সংরক্ষিত):
ভাষা · ডিফল্ট থিম · ডার্ক মোড · **Windows-এর সঙ্গে চালু** · চালু হলে শুধু Tray-তে · System Tray ·
Desktop Notifications · অটো ওয়ালপেপার ও সময়ের ব্যবধান · অ্যানিমেশন · পারফরম্যান্স মোড · ব্যাকআপ · **ডিফল্ট সেটিংস**।

**Windows-এর সঙ্গে চালু:** শুধু আপনার অ্যাকাউন্টের রেজিস্ট্রিতে (`HKCU\...\CurrentVersion\Run`) লেখা হয়।
Task Manager → Startup apps-এ "Golden Glass" নামে দেখা যায়; সেখান থেকে বন্ধ করলে সেটিংস পেজ তা দেখায়।
একই সময়ে অ্যাপ দুবার চালু হলে দ্বিতীয়টি নিজে থেকে বন্ধ হয়ে যায়।

**ডিফল্ট সেটিংস:** সব সেটিং প্রথম দিনের মতো হয় ও অ্যাপ রিস্টার্ট হয়। আপনার যোগ করা ছবি, কাস্টম থিম,
ফোল্ডারের রং, শর্টকাট, স্টার্টআপ ও Right-click মেনু অক্ষত থাকে।

**System Tray মেনু:** ড্যাশবোর্ড খুলুন · পরবর্তী ওয়ালপেপার · Pause/Resume · থিম পরিবর্তন (সব থিম, বর্তমানটিতে ✓) ·
সেটিংস · সম্পূর্ণ বন্ধ (Exit)।

**ব্যাকআপ ও রিস্টোর** (বাম মেনু → "ব্যাকআপ ও রিস্টোর"):
- একটি `.ggbackup` ফাইলে: সব সেটিংস, থিম, Appearance, ওয়ালপেপারের তালিকা ও প্রিয়, ফোল্ডার রং ও ড্রাইভ আইকনের রেকর্ড,
  উইজেট ও শর্টকাট — চাইলে আপনার যোগ করা ছবিও।
- রিস্টোর: ফাইল যাচাই হয় (ফরম্যাট, ভার্সন, ডেটাবেস অক্ষত কি না, ক্ষতিকর পাথ) → বিস্তারিত দেখিয়ে নিশ্চিত করতে বলে →
  বর্তমান অবস্থার **নিরাপত্তা ব্যাকআপ** নেয় → রিস্টোর → অ্যাপ রিস্টার্ট। পুরনো ভার্সনের ব্যাকআপও কাজ করে।
- সাপ্তাহিক স্বয়ংক্রিয় ব্যাকআপ (শুধু সেটিংস, ছবি ছাড়া; সর্বশেষ ৩টি রাখা হয়) — ডেটা ফোল্ডারের `backups\`-এ।
- ব্যাকআপে থাকে না: ফোল্ডারের ভেতরের রঙিন আইকন ফাইল (সেগুলো ফোল্ডারেই থাকে), স্টার্টআপ ও Right-click মেনু
  (Windows রেজিস্ট্রির সেটিং — নতুন কম্পিউটারে আবার চালু করুন)।

---

## 📦 EXE ও Installer তৈরি (Phase 10)

একটি কমান্ডেই সব (প্রজেক্ট ফোল্ডার থেকে, প্রায় ২ মিনিট):
```powershell
powershell -ExecutionPolicy Bypass -File scripts\build.ps1
```
| ধাপ | কী হয় |
|---|---|
| 1 | সব টেস্ট (`-SkipTests` দিলে বাদ) |
| 2 | `make_assets.py` — `logo.ico`, Installer-এর সোনালি ছবি (৭টি স্ক্রিন-স্কেলিং মাপে), Splash, EXE-এর ভার্সন তথ্য |
| 3 | PyInstaller (`scripts\GoldenGlass.spec`) → `dist\GoldenGlass\GoldenGlass.exe` + `_internal\` |
| 4 | `validate_bundle.py` — শুধু bundle-এর ভেতরের ফাইল দিয়ে সব পেজ × ২ ভাষা × ২ থিম + ৩টি উইজেট খুলে দেখে |
| 5 | Inno Setup → `dist\GoldenGlass-Setup.exe` (`-NoInstaller` দিলে বাদ) |
| 6 | আকার ও SHA256 দেখায়, `dist\GoldenGlass-Setup.exe.sha256.txt`-এ লেখে |

**আকার:** PySide6-এর পুরো Qt ৪২৬ MB; অপ্রয়োজনীয় অংশ (WebEngine, 3D, Multimedia, অন্য Control Style …) বাদ দিয়ে
অ্যাপ ফোল্ডার **১৪২ MB**, Installer **৪২ MB**। সব রাখতে চাইলে: `$env:GG_SLIM="0"` দিয়ে build।
EXE "onedir" ধরনের (এক ফাইলের নয়) — দ্রুত চালু হয় এবং Antivirus-এর ভুল সতর্কতা কম আসে। UPX ব্যবহার হয় না একই কারণে।

**Installer যা করে:**
- শুরুতে ভাষা বাছাই (বাংলা / English), সোনালি Splash Screen, স্বাগতম পাতা, জরুরি তথ্য (SmartScreen), ফোল্ডার বাছাই
- **Administrator লাগে না** — শুধু আপনার জন্য `%LOCALAPPDATA%\Programs\Golden Glass Desktop`-এ বসে
- Start মেনু শর্টকাট; ঐচ্ছিক: ডেস্কটপ শর্টকাট, Windows-এর সঙ্গে চালু; শেষে "এখনই চালু করুন"
- আপডেট: একই Installer-এর নতুন ভার্সন চালালে চালু থাকা অ্যাপ বন্ধ করে পুরনো ফাইল বদলে দেয় — আপনার ডেটা অক্ষত থাকে
- শুধু 64-bit Windows 10/11-এ চলে

**Uninstall** (Settings → Apps → Golden Glass Desktop):
- চালু থাকা অ্যাপ বন্ধ করে, Right-click মেনু সরায়, ড্রাইভ আইকন ফেরায়, Startup এন্ট্রি মোছে — সবসময়
- জিজ্ঞেস করে (ডিফল্ট "না"): ফোল্ডারের রং ফেরাবে কি না · আপনার ডেটা (`%LOCALAPPDATA%\GoldenGlassDesktop`) মুছবে কি না

### ⚠️ SmartScreen ও Smart App Control

EXE ও Installer-এ **ডিজিটাল স্বাক্ষর নেই** (Code Signing Certificate কিনতে খরচ লাগে; এই Free সংস্করণে নেই)। তাই:

| Windows-এর অবস্থা | কী দেখাবে | ব্যবহারকারী কী করবেন |
|---|---|---|
| সাধারণ (SmartScreen) | "Windows protected your PC" | **More info → Run anyway** — একবারই লাগে |
| Smart App Control **চালু** (Windows 11-এর নতুন ইনস্টলে) | "An Application Control policy has blocked this file" — কোনো বোতাম নেই | চলবে না। হয় Smart App Control বন্ধ করতে হবে (Windows Security → App & browser control), নয়তো স্বাক্ষরিত সংস্করণ লাগবে |

> SmartScreen বা Smart App Control **এড়িয়ে যাওয়ার কোনো কৌশল এই প্রজেক্টে নেই এবং থাকবে না।**
> এই প্রজেক্টের পরিকল্পনা: **SignPath Foundation**-এর বিনামূল্যের ওপেন সোর্স স্বাক্ষর (উপরের "Code signing" দেখুন)।
> GitHub-এ Release build: `v*` ট্যাগ push করলে `.github/workflows/release.yml` চলে — স্বাক্ষর চালু থাকলে
> দুবার SignPath-এ অনুমোদন চায় (১: অ্যাপ + Uninstaller, ২: Installer)। স্থানীয় build (`build.ps1`) সবসময় স্বাক্ষরহীন।
>
> অন্য (খরচসাপেক্ষ) বিকল্প: Microsoft-এর Azure-ভিত্তিক **Trusted Signing** সেবা (নাম ও শর্ত বদলাতে পারে,
> Microsoft-এর সাইটে দেখে নিন) অথবা কোনো CA থেকে কেনা Code Signing Certificate।
> সময়ের সঙ্গে অনেকে নামালে SmartScreen-এর সতর্কতা কমে আসে, কিন্তু Smart App Control স্বাক্ষর ছাড়া মানে না।

ব্যবহারকারীরা ফাইল ঠিক আছে কি না যাচাই করতে পারেন: `Get-FileHash .\GoldenGlass-Setup.exe` → `.sha256.txt`-এর সঙ্গে মেলান।

---

## 📂 ফোল্ডার কাঠামো

```text
├── main.py                     ← অ্যাপ শুরুর ফাইল
├── requirements.txt            ← রানটাইম প্যাকেজ (PySide6, psutil)
├── requirements-dev.txt        ← + pytest, coverage, pyflakes, pyinstaller
├── app/
│   ├── core/                   ← app_info (নাম/ভার্সন), paths, logger, i18n (বাংলা/ইংরেজি), single instance, restart
│   ├── database/               ← SQLite সংযোগ ও Migration System (v1–v7)
│   ├── services/               ← আসল কাজ: ওয়ালপেপার, ফোল্ডার রং, ড্রাইভ, থিম, উইজেট, স্টার্টআপ, ব্যাকআপ …
│   ├── controllers/            ← QML-এর সঙ্গে সংযোগ (App, Wallpapers, Folders, Drives, Themes, Widgets, Tray …)
│   ├── models/                 ← ওয়ালপেপার গ্যালারির মডেল
│   └── utils/                  ← image provider, Windows 11 rounded corner
├── ui/
│   ├── qml/                    ← Main.qml (মূল উইন্ডো), DesktopWidgets.qml
│   ├── components/             ← পুনর্ব্যবহারযোগ্য UI: GlassCard, GlowButton, Sidebar …
│   ├── pages/                  ← ১০টি পেজ (Dashboard … About)
│   ├── widgets/                ← ডেস্কটপ উইজেট (ঘড়ি, সিস্টেম, শর্টকাট)
│   └── themes/Theme.qml        ← রং, মাপ, অ্যানিমেশন (Design System)
├── assets/
│   ├── icons/                  ← সাদা SVG আইকন (রান-টাইমে যেকোনো রঙে বদলানো হয়)
│   ├── images/                 ← logo.svg (+ build-এর সময় তৈরি logo.ico)
│   ├── wallpapers/             ← ক্যাটাগরি অনুযায়ী (শুধু লাইসেন্স থাকা ছবি)
│   └── fonts/
├── installer/                  ← GoldenGlass.iss, Bengali.isl, info-before-*.txt, images/ (build-এ তৈরি)
├── scripts/                    ← check.ps1, build.ps1, GoldenGlass.spec, make_assets.py, validate_bundle.py
├── tests/                      ← pytest টেস্ট
├── .github/workflows/release.yml ← GitHub-এ Release build (+ SignPath স্বাক্ষর); scripts/ci_release.ps1, inno_signhook.ps1
├── .signpath/                  ← SignPath-এর artifact configuration (কোন ফাইলে স্বাক্ষর হবে)
├── requirements-build.txt      ← Release build-এর হুবহু প্যাকেজ ভার্সন
├── LICENSE · THIRD_PARTY_NOTICES.md · CODE_SIGNING_POLICY.md
└── dist/                       ← তৈরি হওয়া GoldenGlass\ (EXE) ও GoldenGlass-Setup.exe
```

## 💾 আপনার ডেটা কোথায় থাকে

`%LOCALAPPDATA%\GoldenGlassDesktop\`
- `goldenglass.db` — সব সেটিংস, ওয়ালপেপারের তালিকা, প্রিয় ও পরিবর্তনের ইতিহাস (SQLite)
- `wallpapers\` — আপনার যোগ করা ছবির কপি (ক্যাটাগরি অনুযায়ী)
- `thumbnails\` — গ্যালারির ছোট প্রিভিউ (মুছে ফেললেও সমস্যা নেই, আবার তৈরি হবে)
- `shell_icons\` — Right-click মেনুর ছোট রঙিন আইকন
- `drive_icons\` — File Explorer-এর কাস্টম ড্রাইভ আইকন (মুছে গেলে অ্যাপ পরের বার নিজে আবার তৈরি করে)
- `backups\` — স্বয়ংক্রিয় ও রিস্টোরের আগের নিরাপত্তা ব্যাকআপ
- `logs\goldenglass.log` — Error হলে এখানে কারণ লেখা থাকে

এখানে লিখতে Administrator অনুমতি লাগে না। অ্যাপের About পেজ থেকে "ফোল্ডার খুলুন" চাপলেও এটি খোলে।

---

## 🩹 সাধারণ সমস্যা ও সমাধান

| সমস্যা | সমাধান |
|---|---|
| `'python' is not recognized` | Python ইনস্টলের সময় "Add to PATH" টিক দেওয়া হয়নি। Python আবার ইনস্টল করুন (Modify → Add to PATH), অথবা `py` কমান্ড ব্যবহার করুন। |
| `pip.exe … blocked by Application Control policy` | `pip` এর বদলে `.\.venv\Scripts\python.exe -m pip …` লিখুন। |
| `ModuleNotFoundError: No module named 'PySide6'` | venv-এর Python দিয়ে চালাচ্ছেন না। `.\.venv\Scripts\python.exe main.py` লিখুন, অথবা VS Code-এর নিচে ডানদিকে Interpreter হিসেবে `.venv` বেছে নিন। |
| `.venv\Scripts\Activate.ps1 cannot be loaded … running scripts is disabled` | activate করার দরকার নেই — উপরের মতো সরাসরি `.\.venv\Scripts\python.exe` লিখুন। |
| উইন্ডো খোলে না, কিছু দেখায় না | Terminal-এ QML error দেখুন, এবং `%LOCALAPPDATA%\GoldenGlassDesktop\logs\goldenglass.log` খুলুন। |
| পুরনো/দুর্বল PC-তে ধীর | সেটিংস → **পারফরম্যান্স মোড** চালু করুন (Blur ও Glow বন্ধ হয়)। |
| Windows 10-এ কোণা গোল নয় | স্বাভাবিক — গোল কোণা Windows 11-এর নিজস্ব ফিচার। |
| ✕ চাপার পরও অ্যাপ বন্ধ হয় না | এটি ইচ্ছাকৃত — অ্যাপ Tray-তে চলছে। Tray আইকনে Right-click → Exit, অথবা সেটিংসে "System Tray-তে রাখুন" বন্ধ করুন। |
| "ওয়ালপেপার পরিবর্তন করা যায়নি" | লগ ফাইল দেখুন। ছবির ফাইলটি সরানো/মুছে ফেলা হয়ে থাকলে গ্যালারি থেকে সেটি নিজে থেকেই সরে যাবে। |
| ফোল্ডারের রং Explorer-এ সঙ্গে সঙ্গে বদলায়নি | Explorer-এ **F5** চাপুন। তবুও না বদলালে ফোল্ডারটি একবার বন্ধ করে খুলুন। |
| Right-click মেনু দেখা যাচ্ছে না (Windows 11) | Right-click → **"Show more options"**, অথবা ফোল্ডার নির্বাচন করে **Shift+F10**। |
| "এই ফোল্ডারে লেখার অনুমতি নেই" | ফোল্ডারটি অন্য ব্যবহারকারীর বা সুরক্ষিত। নিজের ফোল্ডারে (Desktop, Documents, D:\ ইত্যাদি) চেষ্টা করুন। |
| ড্রাইভের আইকন This PC-তে বদলায়নি | This PC-তে **F5** চাপুন; তবুও না হলে File Explorer বন্ধ করে আবার খুলুন। |
| ড্রাইভের আইকন ফাঁকা/ভাঙা দেখায় | অ্যাপের ডেটা ফোল্ডারের `drive_icons` মুছে ফেলা হয়েছে। Drive Monitor-এ "সব আসল আইকন ফেরান" চাপুন। |
| "An Application Control policy has blocked this file" | Smart App Control স্বাক্ষরবিহীন EXE আটকাচ্ছে — উপরের "SmartScreen ও Smart App Control" অংশ দেখুন। ডেভেলপমেন্টে `python main.py` ঠিকই চলে। |
| Build-এ `Inno Setup 6 পাওয়া যায়নি` | `winget install JRSoftware.InnoSetup`, অথবা শুধু EXE চাইলে `build.ps1 -NoInstaller`। |
| ওয়ালপেপার ঝাপসা দেখায় | ছবিটি আপনার স্ক্রিনের চেয়ে ছোট (বিস্তারিত প্যানেলে সতর্কতা দেখায়)। বড় রেজোলিউশনের ছবি ব্যবহার করুন। |

---

## 🔐 গোপনীয়তা ও নিরাপত্তা

- কোনো বিজ্ঞাপন, লাইসেন্স কী, সাবস্ক্রিপশন বা অ্যাক্টিভেশন নেই
- কোনো ব্যক্তিগত তথ্য সংগ্রহ বা ইন্টারনেটে পাঠানো হয় না
- Administrator অনুমতি লাগে না, Windows System File পরিবর্তন করা হয় না
- নেটওয়ার্ক স্ট্যাটাস শুধু কম্পিউটারের নিজস্ব ইন্টারফেস দেখে নির্ণয় করা হয় — কোনো সার্ভারে রিকোয়েস্ট যায় না

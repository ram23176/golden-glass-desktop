; =====================================================================
;  Golden Glass Desktop — Inno Setup Installer স্ক্রিপ্ট
;  ফল: dist\GoldenGlass-Setup.exe
;
;  সরাসরি নয়, scripts\build.ps1 এটি চালায় (আগে PyInstaller দিয়ে dist\GoldenGlass তৈরি হয়)।
;  হাতে চালাতে:  ISCC.exe /DAppVersion=1.1.0 installer\GoldenGlass.iss
;
;  নীতি:
;   • Administrator লাগে না — শুধু বর্তমান ইউজারের জন্য (%LOCALAPPDATA%\Programs) ইনস্টল হয়
;   • Windows-এর কোনো সিস্টেম ফাইল ছোঁয় না; registry-তে শুধু HKCU (নিজের ইউজার) অংশ
;   • Uninstall করলে ড্রাইভ আইকন, ডান-ক্লিক মেনু ও Startup এন্ট্রি ফেরানো/মোছা হয়;
;     ফোল্ডারের রং ফেরানো ও ব্যক্তিগত ডেটা মোছা — ইউজারকে জিজ্ঞেস করে (ডিফল্ট: না)
; =====================================================================

#ifndef AppVersion
  #define AppVersion "1.1.0"
#endif
#define AppName      "Golden Glass Desktop"
#define AppExe       "GoldenGlass.exe"
#define AppPublisher "Golden Glass"
#define AppDataName  "GoldenGlassDesktop"
#define BundleDir    "..\dist\GoldenGlass"

[Setup]
; AppId কখনো বদলাবেন না — এটি দিয়েই Windows পুরনো ভার্সন চিনে আপডেট করে
AppId={{15B79A72-1623-4778-83DE-C1B9E92D1DE8}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppCopyright=Free software - {#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
DisableWelcomePage=no
UsePreviousAppDir=yes
; ---- নিরাপত্তা: Admin ছাড়া, শুধু 64-bit Windows 10/11 ----
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
; ---- চেহারা ----
WizardStyle=modern
WizardImageFile=images\wizard-164x314.bmp,images\wizard-192x386.bmp,images\wizard-246x459.bmp,images\wizard-273x556.bmp,images\wizard-328x604.bmp,images\wizard-355x700.bmp,images\wizard-410x797.bmp
WizardSmallImageFile=images\small-55x55.bmp,images\small-64x68.bmp,images\small-83x80.bmp,images\small-92x97.bmp,images\small-110x106.bmp,images\small-119x123.bmp,images\small-138x140.bmp
SetupIconFile=..\assets\images\logo.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
ShowLanguageDialog=yes
LanguageDetectionMethod=uilanguage
; ---- আউটপুট ----
OutputDir=..\dist
OutputBaseFilename=GoldenGlass-Setup
Compression=lzma2/max
SolidCompression=yes
SetupLogging=yes
CloseApplications=yes
VersionInfoVersion={#AppVersion}.0
VersionInfoCompany={#AppPublisher}
VersionInfoDescription={#AppName} Setup
VersionInfoProductName={#AppName}
VersionInfoProductVersion={#AppVersion}
#ifdef SignHook
; শুধু CI-তে (scripts\ci_release.ps1): Uninstaller-এ SignPath-এর স্বাক্ষর বসানোর ব্যবস্থা।
; "gg" নামের Sign Tool কমান্ড ISCC-কে /Sgg=... দিয়ে দেওয়া হয় — scripts\inno_signhook.ps1 দেখুন।
SignTool=gg
SignedUninstaller=yes
#endif

[Languages]
; বাংলা প্রথমে — অ্যাপের ডিফল্ট ভাষাও বাংলা
Name: "bn"; MessagesFile: "compiler:Default.isl,Bengali.isl"; InfoBeforeFile: "info-before-bn.txt"
Name: "en"; MessagesFile: "compiler:Default.isl"; InfoBeforeFile: "info-before-en.txt"

[CustomMessages]
bn.TaskStartup=Windows চালু হলে Golden Glass Desktop চালু হোক (ট্রে-তে, নীরবে)
en.TaskStartup=Start Golden Glass Desktop with Windows (quietly, in the tray)
bn.GroupOther=অন্যান্য:
en.GroupOther=Other:
bn.AskRestoreFolders=আপনি যেসব ফোল্ডারে রং দিয়েছিলেন, সেগুলোর আসল আইকন কি ফিরিয়ে দেব?%n%n• হ্যাঁ — সব ফোল্ডার আগের মতো সাধারণ চেহারায় ফিরবে।%n• না — ফোল্ডারগুলো রঙিনই থাকবে (অ্যাপ ছাড়াও ঠিকমতো দেখা যাবে)।
en.AskRestoreFolders=Restore the original icons of the folders you colored?%n%n• Yes — all folders go back to their normal look.%n• No — the folders stay colored (they keep working without the app).
bn.AskDeleteData=আপনার সেটিংস, থিম, যোগ করা ওয়ালপেপার, ব্যাকআপ তালিকা ও লগ কি মুছে ফেলব?%n%n%1%n%n• হ্যাঁ — সব ব্যক্তিগত ডেটা মুছে যাবে (ফেরানো যাবে না)।%n• না — রেখে দেওয়া হবে; পরে আবার ইনস্টল করলে সব আগের মতো পাবেন।%n%nসতর্কতা: ফোল্ডারের রং না ফিরিয়ে ডেটা মুছলে পরে অ্যাপ দিয়ে সেগুলো আর ফেরানো যাবে না।
en.AskDeleteData=Delete your settings, themes, added wallpapers, backup list and logs?%n%n%1%n%n• Yes — all personal data is removed (cannot be undone).%n• No — it is kept; reinstalling later brings everything back.%n%nNote: if folder colors were not restored, deleting the data means the app can no longer restore them later.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "startup"; Description: "{cm:TaskStartup}"; GroupDescription: "{cm:GroupOther}"; Flags: unchecked

[InstallDelete]
; আপডেটের সময় পুরনো ভার্সনের অপ্রয়োজনীয় ফাইল যেন থেকে না যায়
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#BundleDir}\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#BundleDir}\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs
; ওপেন সোর্স লাইসেন্স ও তৃতীয় পক্ষের লাইসেন্স তথ্য (MIT, LGPL ইত্যাদির শর্ত)
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; DestName: "THIRD_PARTY_NOTICES.txt"; Flags: ignoreversion
; Splash Screen-এর ছবি — শুধু Setup চলার সময় অস্থায়ীভাবে লাগে, ইনস্টল হয় না
Source: "images\splash.bmp"; Flags: dontcopy

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"; Comment: "{#AppName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Comment: "{#AppName}"; Tasks: desktopicon

[Registry]
; অ্যাপের Settings → "Windows চালু হলে চালু" একই নাম ও একই কমান্ড ব্যবহার করে, তাই দুটো মিলে যায়
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "{#AppDataName}"; ValueData: """{app}\{#AppExe}"" --startup"; Tasks: startup
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"; ValueType: none; ValueName: "{#AppDataName}"; Flags: deletevalue; Tasks: startup

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Code]
const
  RunKey      = 'Software\Microsoft\Windows\CurrentVersion\Run';
  ApprovedKey = 'Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run';
  RunValue    = '{#AppDataName}';

{ ---------- Splash Screen: Setup চালুর সময় ১.৪ সেকেন্ড সোনালি লোগো ---------- }
procedure ShowSplash;
var
  Splash: TSetupForm;
  Img: TBitmapImage;
begin
  ExtractTemporaryFile('splash.bmp');
  Splash := CreateCustomForm(ScaleX(560), ScaleY(320), True, True);
  try
    Splash.BorderStyle := bsNone;
    Splash.Position := poScreenCenter;
    Img := TBitmapImage.Create(Splash);
    Img.Parent := Splash;
    Img.Align := alClient;
    Img.Stretch := True;
    Img.Bitmap.LoadFromFile(ExpandConstant('{tmp}\splash.bmp'));
    Splash.Show;
    Splash.Repaint;
    Sleep(1400);
  finally
    Splash.Free;
  end;
end;

procedure InitializeWizard;
begin
  if not WizardSilent then
    ShowSplash;
end;

{ ---------- চালু থাকা অ্যাপ ভদ্রভাবে বন্ধ করা (ফাইল লক থাকলে আপডেট/আনইনস্টল আটকে যায়) ---------- }
function QuitRunningApp(const Exe: String): Boolean;
var
  Code: Integer;
begin
  Result := False;
  if FileExists(Exe) and Exec(Exe, '--quit', '', SW_HIDE, ewWaitUntilTerminated, Code) and (Code = 0) then
  begin
    Log('চালু থাকা Golden Glass Desktop-কে বন্ধ হতে বলা হয়েছে');
    Sleep(2000);   { অ্যাপ নিজের কাজ গুছিয়ে বন্ধ হওয়ার সময় }
    Result := True;
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  QuitRunningApp(ExpandConstant('{app}\{#AppExe}'));
  Result := '';
end;

{ ---------- Uninstall: অ্যাপ যা যা বদলেছিল তা ফেরানো ---------- }
procedure RunTool(const Exe, Params: String);
var
  Code: Integer;
begin
  if Exec(Exe, Params, '', SW_HIDE, ewWaitUntilTerminated, Code) then
    Log(Format('%s %s → exit %d', [ExtractFileName(Exe), Params, Code]))
  else
    Log(Format('%s %s চালানো যায়নি', [ExtractFileName(Exe), Params]));
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Exe, DataDir: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    Exe := ExpandConstant('{app}\{#AppExe}');
    if FileExists(Exe) then
    begin
      QuitRunningApp(Exe);
      if (not UninstallSilent) and
         (MsgBox(CustomMessage('AskRestoreFolders'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES) then
        RunTool(Exe, '--restore-all-folders');
      RunTool(Exe, '--unregister-shell');      { ডান-ক্লিক মেনু সরানো }
      RunTool(Exe, '--restore-drive-icons');   { ড্রাইভ আইকনের ছবি ডেটা ফোল্ডারে থাকে — তাই সবসময় ফেরানো }
    end;
    RegDeleteValue(HKCU, RunKey, RunValue);
    RegDeleteValue(HKCU, ApprovedKey, RunValue);
  end;

  if CurUninstallStep = usPostUninstall then
  begin
    DataDir := ExpandConstant('{localappdata}\{#AppDataName}');
    if (not UninstallSilent) and DirExists(DataDir) and
       (MsgBox(FmtMessage(CustomMessage('AskDeleteData'), [DataDir]), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES) then
      DelTree(DataDir, True, True, True);
  end;
end;

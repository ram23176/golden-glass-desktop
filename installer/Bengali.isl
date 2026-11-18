; Golden Glass Desktop-এর Installer-এর বাংলা বার্তা
; Inno Setup-এ অফিসিয়াল বাংলা অনুবাদ নেই — এখানে প্রধান পাতা ও বোতামগুলোর অনুবাদ।
; GoldenGlass.iss-এ "compiler:Default.isl,Bengali.isl" — যে বার্তা এখানে নেই, সেটি ইংরেজিতে দেখাবে।
; ফাইলটি UTF-8 (BOM সহ) হতে হবে।

[LangOptions]
LanguageName=বাংলা
LanguageID=$0845
LanguageCodePage=0
DialogFontName=Nirmala UI
WelcomeFontName=Nirmala UI

[Messages]
SetupAppTitle=সেটআপ
SetupWindowTitle=সেটআপ - %1
UninstallAppTitle=আনইনস্টল
UninstallAppFullTitle=%1 আনইনস্টল
ConfirmTitle=নিশ্চিত করুন
ErrorTitle=ত্রুটি

SelectLanguageTitle=সেটআপের ভাষা বেছে নিন
SelectLanguageLabel=ইনস্টলের সময় কোন ভাষা ব্যবহার হবে, বেছে নিন।

ExitSetupTitle=সেটআপ বন্ধ করবেন?
ExitSetupMessage=সেটআপ এখনো শেষ হয়নি। এখন বন্ধ করলে প্রোগ্রামটি ইনস্টল হবে না।%n%nপরে যেকোনো সময় আবার সেটআপ চালিয়ে ইনস্টল শেষ করতে পারবেন।%n%nসেটআপ বন্ধ করবেন?

ButtonBack=< &পেছনে
ButtonNext=&পরবর্তী >
ButtonInstall=&ইনস্টল
ButtonOK=ঠিক আছে
ButtonCancel=বাতিল
ButtonYes=&হ্যাঁ
ButtonYesToAll=সবগুলোতে হ্যাঁ
ButtonNo=&না
ButtonNoToAll=সবগুলোতে না
ButtonFinish=&শেষ
ButtonBrowse=&খুঁজুন...
ButtonWizardBrowse=খুঁ&জুন...
ButtonNewFolder=&নতুন ফোল্ডার

BrowseDialogTitle=ফোল্ডার বেছে নিন
BrowseDialogLabel=নিচের তালিকা থেকে একটি ফোল্ডার বেছে নিয়ে "ঠিক আছে" চাপুন।
NewFolderName=নতুন ফোল্ডার

WelcomeLabel1=[name] সেটআপে স্বাগতম
WelcomeLabel2=এটি আপনার কম্পিউটারে [name/ver] ইনস্টল করবে।%n%nসম্পূর্ণ বিনামূল্যে — কোনো বিজ্ঞাপন, লাইসেন্স কী বা Administrator অনুমতি লাগে না।%n%nএগোতে "পরবর্তী" চাপুন।

WizardInfoBefore=জরুরি তথ্য
InfoBeforeLabel=এগোনোর আগে নিচের তথ্যটুকু পড়ে নিন।
InfoBeforeClickLabel=সেটআপ চালিয়ে যেতে প্রস্তুত হলে "পরবর্তী" চাপুন।

WizardSelectDir=কোথায় ইনস্টল হবে
SelectDirDesc=[name] কোন ফোল্ডারে ইনস্টল হবে?
SelectDirLabel3=সেটআপ [name] নিচের ফোল্ডারে ইনস্টল করবে।
SelectDirBrowseLabel=এগোতে "পরবর্তী" চাপুন। অন্য ফোল্ডার চাইলে "খুঁজুন" চাপুন।
DiskSpaceGBLabel=কমপক্ষে [gb] GB খালি জায়গা লাগবে।
DiskSpaceMBLabel=কমপক্ষে [mb] MB খালি জায়গা লাগবে।
DirExistsTitle=ফোল্ডারটি আগে থেকেই আছে
DirExists=এই ফোল্ডারটি:%n%n%1%n%nআগে থেকেই আছে। তবুও এখানেই ইনস্টল করবেন?
DirDoesntExistTitle=ফোল্ডারটি নেই
DirDoesntExist=এই ফোল্ডারটি:%n%n%1%n%nনেই। ফোল্ডারটি তৈরি করে নেব?

WizardSelectTasks=বাড়তি কাজ বেছে নিন
SelectTasksDesc=আর কী কী করা হবে?
SelectTasksLabel2=[name] ইনস্টলের সময় সেটআপ আর যা যা করবে, সেগুলো বেছে নিয়ে "পরবর্তী" চাপুন।

WizardReady=ইনস্টলের জন্য প্রস্তুত
ReadyLabel1=সেটআপ এখন আপনার কম্পিউটারে [name] ইনস্টল শুরু করতে প্রস্তুত।
ReadyLabel2a=ইনস্টল শুরু করতে "ইনস্টল" চাপুন, কিছু বদলাতে চাইলে "পেছনে" চাপুন।
ReadyLabel2b=ইনস্টল শুরু করতে "ইনস্টল" চাপুন।
ReadyMemoDir=ইনস্টলের ফোল্ডার:
ReadyMemoTasks=বাড়তি কাজ:

WizardPreparing=ইনস্টলের প্রস্তুতি
PreparingDesc=সেটআপ আপনার কম্পিউটারে [name] ইনস্টলের প্রস্তুতি নিচ্ছে।

WizardInstalling=ইনস্টল হচ্ছে
InstallingLabel=একটু অপেক্ষা করুন, [name] ইনস্টল হচ্ছে...

FinishedHeadingLabel=[name] ইনস্টল সম্পূর্ণ
FinishedLabelNoIcons=আপনার কম্পিউটারে [name] ইনস্টল করা শেষ হয়েছে।
FinishedLabel=আপনার কম্পিউটারে [name] ইনস্টল করা শেষ হয়েছে। Start মেনু বা ডেস্কটপের শর্টকাট থেকে অ্যাপটি চালু করতে পারবেন।
ClickFinish=সেটআপ বন্ধ করতে "শেষ" চাপুন।

StatusClosingApplications=চালু থাকা অ্যাপ বন্ধ করা হচ্ছে...
StatusCreateDirs=ফোল্ডার তৈরি হচ্ছে...
StatusExtractFiles=ফাইল কপি হচ্ছে...
StatusCreateIcons=শর্টকাট তৈরি হচ্ছে...
StatusCreateRegistryEntries=সেটিংস লেখা হচ্ছে...
StatusSavingUninstall=আনইনস্টলের তথ্য রাখা হচ্ছে...
StatusRunProgram=ইনস্টল শেষ করা হচ্ছে...
StatusRollback=পরিবর্তনগুলো ফেরানো হচ্ছে...

ConfirmUninstall=আপনি কি সত্যিই %1 সম্পূর্ণ সরিয়ে ফেলতে চান?
UninstallStatusLabel=একটু অপেক্ষা করুন, %1 সরানো হচ্ছে...
UninstalledAll=%1 সফলভাবে সরানো হয়েছে।
UninstalledMost=%1 সরানো শেষ।%n%nকিছু ফাইল সরানো যায়নি — সেগুলো নিজে মুছে ফেলতে পারেন।
WizardUninstalling=আনইনস্টলের অবস্থা
StatusUninstalling=%1 সরানো হচ্ছে...

[CustomMessages]
AdditionalIcons=বাড়তি শর্টকাট:
CreateDesktopIcon=ডেস্কটপে শর্টকাট তৈরি করুন
LaunchProgram=%1 এখনই চালু করুন
UninstallProgram=%1 আনইনস্টল করুন

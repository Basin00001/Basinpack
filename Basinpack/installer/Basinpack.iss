#define MyAppName "Basinpack"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "Basinpack"
#define MyAppExeName "Basinpack.exe"

[Setup]
AppId={{A5A9C34C-7F1B-4A71-9F1A-2E0B8F8A31C2}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Basinpack
DefaultGroupName=Basinpack
OutputDir=Output
OutputBaseFilename=Basinpack-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64

[Files]
Source: "..\dist\Basinpack\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\Basinpack"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\Basinpack"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Дополнительные задачи:"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Запустить Basinpack"; Flags: postinstall nowait skipifsilent

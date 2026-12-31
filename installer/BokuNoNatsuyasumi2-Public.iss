; Asset-free public Inno Setup installer for Boku no Natsuyasumi 2 (Native Windows x64 Port)
; Installs launcher, runner, shortcuts, and uninstaller. Users supply their own SCPS_150.26 + data\game.iso.

#define AppName "Boku no Natsuyasumi 2"
#define AppVersion "1.0.0"
#define AppExe "BokuNoNatsuyasumi2.exe"

[Setup]
AppId={{8F6A4B31-2C9E-4B17-A5D2-15026B0C2002}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Boku2 Windows Port
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\local\installer\output
OutputBaseFilename=BokuNoNatsuyasumi2-Setup-v1.0.0
SetupIconFile=assets\boku2.ico
WizardImageFile=assets\wizard_banner.bmp
WizardSmallImageFile=assets\wizard_small.bmp
WizardStyle=modern
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2/max
SolidCompression=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &Desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Dirs]
Name: "{app}\data"

[Files]
Source: "..\local\installer\BokuNoNatsuyasumi2.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\local\testing-accel\standalone-smoke\ps2EntryRunner-unified-v7.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\play.cmd"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExe}"
Name: "{group}\Open Install Folder (Add game.iso & SCPS_150.26)"; Filename: "{app}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExe}"; Tasks: desktopicon

; Inno Setup script for Boku no Natsuyasumi 2 (Native Windows x64 Port)
; Builds a local personal installer using your own disc image & ELF (never commit built outputs).

#define AppName "Boku no Natsuyasumi 2"
#define AppVersion "1.0.0"
#define AppExe "BokuNoNatsuyasumi2.exe"

[Setup]
AppId={{8F6A4B31-2C9E-4B17-A5D2-15026B0C2002}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Boku2 Windows Port (Local Build)
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\local\installer\output
OutputBaseFilename=BokuNoNatsuyasumi2-Setup
SetupIconFile=..\local\installer\assets\boku2.ico
WizardImageFile=..\local\installer\assets\wizard_banner.bmp
WizardSmallImageFile=..\local\installer\assets\wizard_small.bmp
WizardStyle=modern
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2/fast
SolidCompression=no
DiskSpanning=yes
DiskSliceSize=2100000000

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &Desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "..\local\installer\BokuNoNatsuyasumi2.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\local\testing-accel\standalone-smoke\ps2EntryRunner-unified-v7.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\local\testing-accel\standalone-smoke\SCPS_150.26"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\local\testing-accel\standalone-smoke\mc0.ps2"; DestDir: "{app}"; Flags: onlyifdoesntexist uninsneveruninstall
Source: "..\..\my ps2 game.iso"; DestDir: "{app}\data"; DestName: "game.iso"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExe}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Launch {#AppName}"; Flags: nowait postinstall skipifsilent

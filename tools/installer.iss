#define AppVersion "0.8.1"
[Setup]
AppId={{E4555954-5D55-4C07-91D7-F15A94ECAB45}
AppName=PhotoSweep
AppVersion={#AppVersion}
VersionInfoVersion={#AppVersion}.0
AppPublisher=PhotoSweep contributors
DefaultDirName={localappdata}\Programs\PhotoSweep
DefaultGroupName=PhotoSweep
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
UninstallDisplayIcon={app}\PhotoSweep.exe
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=PhotoSweep-{#AppVersion}-Windows-x64-Setup
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
AllowNoIcons=yes
CloseApplications=no
RestartApplications=no

[Files]
Source: "..\build\candidate\PhotoSweep\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\THIRD_PARTY.md"; DestDir: "{app}"; Flags: ignoreversion

Source: "..\licenses\*.txt"; DestDir: "{app}\notices"; Flags: ignoreversion
[Icons]
Name: "{group}\PhotoSweep"; Filename: "{app}\PhotoSweep.exe"

[Run]
Filename: "{app}\PhotoSweep.exe"; Description: "Open PhotoSweep"; Flags: postinstall nowait skipifsilent

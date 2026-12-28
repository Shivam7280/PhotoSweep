#define AppVersion "1.0.0"
[Setup]
AppId={{E4555954-5D55-4C07-91D7-F15A94ECAB45}
AppName=PhotoSweep
AppVersion={#AppVersion}
VersionInfoVersion={#AppVersion}.0
AppPublisher=PhotoSweep contributors
VersionInfoProductName=PhotoSweep
VersionInfoProductTextVersion={#AppVersion}
#ifdef PhotoSweepSign
SignTool=PhotoSweepStore
SignedUninstaller=yes
#endif
UsePreviousAppDir=yes
UninstallLogMode=append
DefaultDirName={localappdata}\Programs\PhotoSweep
DefaultGroupName=PhotoSweep
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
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
CloseApplications=yes
CloseApplicationsFilter=PhotoSweep.exe
RestartApplications=no

[Files]
Source: "..\build\candidate\PhotoSweep\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\THIRD_PARTY.md"; DestDir: "{app}"; Flags: ignoreversion

Source: "..\licenses\*.txt"; DestDir: "{app}\notices"; Flags: ignoreversion
[Icons]
Name: "{group}\PhotoSweep"; Filename: "{app}\PhotoSweep.exe"

[Run]
Filename: "{app}\PhotoSweep.exe"; Description: "Open PhotoSweep"; Flags: postinstall nowait skipifsilent

[Code]
const
  Registration = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{E4555954-5D55-4C07-91D7-F15A94ECAB45}_is1';

function GetFileAttributes(Path: String): Cardinal;
  external 'GetFileAttributesW@kernel32.dll stdcall';

function SafeDirectory(Path: String): Boolean;
var
  Flags: Cardinal;
  Parent: String;
begin
  Result := False;
  if Copy(Path, 2, 2) <> ':\' then exit;
  repeat
    Flags := GetFileAttributes(Path);
    if (Flags <> $FFFFFFFF) and ((Flags and $400) <> 0) then exit;
    Parent := RemoveBackslashUnlessRoot(ExtractFileDir(Path));
    if Parent = Path then break;
    Path := Parent;
  until Path = '';
  Result := True;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Folder, Existing, Version: String;
begin
  Folder := RemoveBackslashUnlessRoot(ExpandConstant('{app}'));
  Result := 'Use a new local folder or the existing standalone installation. Close PhotoSweep first.';
  if not SafeDirectory(Folder) then exit;
  if RegKeyExists(HKCU, Registration) then begin
    if not RegQueryStringValue(HKCU, Registration, 'InstallLocation', Existing) then exit;
    if CompareText(Folder, RemoveBackslashUnlessRoot(Existing)) <> 0 then exit;
    if not RegQueryStringValue(HKCU, Registration, 'DisplayVersion', Version) then exit;
    if (Version <> '0.7.0') and (Version <> '0.8.0') then exit;
    if not FileExists(Folder + '\PhotoSweep.exe') or not FileExists(Folder + '\unins000.dat') then exit;
    if DirExists(Folder + '\ocr') or FileExists(Folder + '\MIGRATION.md') or
       FileExists(Folder + '\PRIVACY.md') then exit;
    if not SafeDirectory(Folder + '\_internal') or not SafeDirectory(Folder + '\notices') then exit;
  end else if DirExists(Folder) or FileExists(Folder) then exit;
  Result := '';
end;

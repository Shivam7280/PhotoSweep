#define AppVersion "0.8.6"
[Setup]
AppId={{C4B9D929-B060-4DA0-A329-CC950EF0274A}
AppName=PhotoSweep (Python)
AppVersion={#AppVersion}
VersionInfoVersion={#AppVersion}.0
VersionInfoProductName=PhotoSweep
VersionInfoProductVersion={#AppVersion}.0
VersionInfoProductTextVersion={#AppVersion}
AppPublisher=PhotoSweep contributors
DefaultDirName={localappdata}\Programs\PhotoSweep-Python
DefaultGroupName=PhotoSweep (Python)
PrivilegesRequired=lowest
#ifdef PhotoSweepSign
SignTool=PhotoSweepStore
SignedUninstaller=yes
#endif
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
MinVersion=10.0
LicenseFile=..\LICENSE
OutputDir=..\dist\private
OutputBaseFilename=PhotoSweep-{#AppVersion}-Windows-x64-Python
Compression=lzma2/fast
WizardStyle=modern
DisableProgramGroupPage=yes
AllowNoIcons=yes
UsePreviousAppDir=yes
UninstallLogMode=append
DisableDirPage=auto
CloseApplications=no
RestartApplications=no

[Files]
Source: "preflight.py"; Flags: dontcopy
Source: "upgrade-080.txt"; Flags: dontcopy
Source: "upgrade-081.txt"; Flags: dontcopy
Source: "upgrade-082.txt"; Flags: dontcopy
Source: "upgrade-083.txt"; Flags: dontcopy
Source: "upgrade-084.txt"; Flags: dontcopy
Source: "upgrade-085.txt"; Flags: dontcopy
#include "..\build\online\payload.iss"

[Icons]
Name: "{group}\PhotoSweep"; Filename: "{code:PythonWindow}"; Parameters: "{code:Options} ""{app}\launcher.py"""; WorkingDir: "{app}"

[Code]
const
  UninstallKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{C4B9D929-B060-4DA0-A329-CC950EF0274A}_is1';
var
  Python, Previous, PreviousVersion: String;
  UseInstalledRuntime: Boolean;
  Picker: TInputFileWizardPage;
  ChecksExtracted: Boolean;

function Options(Param: String): String;
begin
  Result := '-I -B';
  if UseInstalledRuntime then Result := Result + ' -S';
end;

function PythonWindow(Param: String): String;
begin
  Result := ExtractFilePath(Python) + 'pythonw.exe';
end;

function InitializeSetup(): Boolean;
var
  Key: String;
begin
  Result := True;
  PreviousVersion := 'fresh';
  if RegKeyExists(HKCU, UninstallKey) then begin
    Result := RegQueryStringValue(HKCU, UninstallKey, 'DisplayVersion', PreviousVersion) and
      ((PreviousVersion = '0.8.0') or (PreviousVersion = '0.8.1') or (PreviousVersion = '0.8.2') or
       (PreviousVersion = '0.8.3') or (PreviousVersion = '0.8.4') or (PreviousVersion = '0.8.5')) and
      RegQueryStringValue(HKCU, UninstallKey, 'InstallLocation', Previous) and
      (Previous <> '') and DirExists(Previous);
    if not Result then begin
      SuppressibleMsgBox('Only registered PhotoSweep Python 0.8.0, 0.8.1, 0.8.2, 0.8.3, 0.8.4 and 0.8.5 installations can be upgraded.',
        mbError, MB_OK, IDOK);
      exit;
    end;
    Previous := RemoveBackslashUnlessRoot(Previous);
    { 0.8.1, 0.8.2, 0.8.3, 0.8.4 and 0.8.5 can inherit a runtime from 0.8.0. Preflight verifies the legacy files
      before using the directory. Never run an interpreter from a shortcut. }
    UseInstalledRuntime := (PreviousVersion = '0.8.0') or DirExists(Previous + '\runtime');
    if not UseInstalledRuntime then exit;
    Key := 'Software\Python\PythonCore\3.12\InstallPath';
    if not RegQueryStringValue(HKCU, Key, 'ExecutablePath', Python) then
      RegQueryStringValue(HKLM64, Key, 'ExecutablePath', Python);
  end;
end;

procedure InitializeWizard();
begin
  if not UseInstalledRuntime then begin
    Picker := CreateInputFilePage(wpLicense, 'Select a prepared Python environment',
      'PhotoSweep requires 64-bit Python 3.12 and its runtime packages.',
      'Select python.exe in a trusted environment with PhotoSweep dependencies installed. Setup does not download or install packages.');
    if PreviousVersion <> 'fresh' then
      Picker.SubCaptionLabel.Caption := 'Select the trusted Python environment you used for ' + PreviousVersion + '. Close PhotoSweep before upgrading.';
    Picker.Add('Python executable:', 'Python|python.exe', '.exe');
    Picker.Values[0] := ExpandConstant('{param:PYTHON|}');
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
  Folder: String;
#ifdef PhotoSweepSign
  MessageFile: TFindRec;
#endif
begin
  Folder := ExpandConstant('{app}');
  Result := 'Use the existing registered location for upgrades or a new folder for fresh installs.';
  if Previous <> '' then begin
    if CompareText(Folder, Previous) <> 0 then exit;
#ifdef PhotoSweepSign
    { The unsigned baseline did not own a separate message file. }
    if FindFirst(AddBackslash(Folder) + 'unins000.msg', MessageFile) then begin
      FindClose(MessageFile);
      Result := 'The uninstaller message file already exists. Setup stopped to protect it.';
      exit;
    end;
#endif
  end else begin
    if DirExists(Folder) or FileExists(Folder) then exit;
  end;
  if not UseInstalledRuntime then Python := Picker.Values[0];
  Result := 'Select a trusted Python 3.12 x64 environment with python.exe and pythonw.exe.';
  if (CompareText(ExtractFileName(Python), 'python.exe') <> 0) or
     (CompareText(ExpandFileName(Python), Python) <> 0) or
     not FileExists(Python) or not FileExists(PythonWindow('')) then exit;
  if not ChecksExtracted then begin
    ExtractTemporaryFile('preflight.py');
    ExtractTemporaryFile('upgrade-080.txt');
    ExtractTemporaryFile('upgrade-081.txt');
    ExtractTemporaryFile('upgrade-082.txt');
    ExtractTemporaryFile('upgrade-083.txt');
    ExtractTemporaryFile('upgrade-084.txt');
    ExtractTemporaryFile('upgrade-085.txt');
    ChecksExtracted := True;
  end;
  Result := 'Check Python 3.12 x64 and the required packages. Setup has not changed the app.';
  if not Exec(Python, Options('') + ' "' + ExpandConstant('{tmp}\preflight.py') +
      '" "' + Folder + '" ' + PreviousVersion, ExpandConstant('{tmp}'), SW_HIDE, ewWaitUntilTerminated, Code) then exit;
  if Code = 3 then Result := 'Installation files are missing, modified or linked. Setup stopped to protect existing files.';
  if Code = 0 then Result := '';
end;

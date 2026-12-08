; Project Ukiyo installer (Inno Setup 6). packaging\build.py runs it with:
;   ISCC.exe /DAppVersion=1.0.0 /DSourceDir=<the built Ukiyo folder> /O<dist> packaging\installer.iss
; It installs the same folder as the portable zip, for the current Windows user only (no administrator rights),
; into %LOCALAPPDATA%\Programs\Ukiyo, where Ukiyo can save the player's things next to Ukiyo.exe.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\build\pyinstaller_dist\Ukiyo"
#endif

[Setup]
; Never change AppId: Windows uses it to know a new version is an update of the same app.
AppId={{6E4B2C1A-9D3F-4A7E-B8C5-2F1D0E9A7B63}
AppName=Ukiyo
AppVersion={#AppVersion}
AppVerName=Project Ukiyo {#AppVersion}
AppPublisher=Roger E
AppPublisherURL=https://github.com/Alta-04/project-ukiyo
AppSupportURL=https://github.com/Alta-04/project-ukiyo/issues
AppUpdatesURL=https://github.com/Alta-04/project-ukiyo/releases
AppCopyright=Copyright (C) 2026 Roger E
VersionInfoVersion={#AppVersion}
VersionInfoProductName=Project Ukiyo
VersionInfoDescription=Project Ukiyo installer
PrivilegesRequired=lowest
DefaultDirName={autopf}\Ukiyo
UsePreviousAppDir=yes
DisableProgramGroupPage=yes
DefaultGroupName=Ukiyo
; The disclaimer (no warranty, safety, anti-cheat) is shown as the page to accept before installing.
LicenseFile=..\DISCLAIMER.md
OutputBaseFilename=Ukiyo-{#AppVersion}-setup
SetupIconFile=ukiyo.ico
UninstallDisplayIcon={app}\Ukiyo.exe
UninstallDisplayName=Ukiyo
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
; Close a running Ukiyo before replacing its files.
CloseApplications=yes
RestartApplications=no

[Tasks]
Name: "desktopicon"; Description: "Put a Ukiyo icon on the desktop"; Flags: unchecked

[InstallDelete]
; An update first removes the old version's own files, so nothing an older version shipped is left behind.
; The player's folders (games, gestures, models, user, godot) are never touched.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Ukiyo"; Filename: "{app}\Ukiyo.exe"; Comment: "Play games with your body"
Name: "{autodesktop}\Ukiyo"; Filename: "{app}\Ukiyo.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Ukiyo.exe"; Description: "Start Ukiyo now"; Flags: nowait postinstall skipifsilent

[Code]
// The uninstaller removes Ukiyo's own files. The player's things are deleted only if they say so (a silent
// uninstall, as run by Ukiyo's own Settings > Uninstall, leaves them: Ukiyo removes them itself afterwards).
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Folders: array[0..5] of String;
  I: Integer;
begin
  if (CurUninstallStep = usUninstall) and not UninstallSilent then
  begin
    if MsgBox('Also delete your Ukiyo games, gestures, settings, logs and the downloaded tracking models?' + #13#10 + #13#10 +
              'Choose No to keep them in ' + ExpandConstant('{app}') + ' (for example to reinstall later). ' +
              'To keep a copy, you can first use Settings > Save a backup in Ukiyo.' + #13#10 + #13#10 +
              'The gamepad driver is a separate program and is not removed.',
              mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
    begin
      Folders[0] := 'games'; Folders[1] := 'gestures'; Folders[2] := 'models';
      Folders[3] := 'user'; Folders[4] := 'godot'; Folders[5] := 'recordings';
      for I := 0 to 5 do
        DelTree(ExpandConstant('{app}\') + Folders[I], True, True, True);
    end;
  end;
end;

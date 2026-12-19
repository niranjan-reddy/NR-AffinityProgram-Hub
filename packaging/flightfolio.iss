#ifndef AppVersion
  #error AppVersion must be supplied by the build script
#endif
#define AppGuid "{E05F2214-5DB1-4D8A-A02F-6EAC6B535F14}"

[Setup]
AppId={{E05F2214-5DB1-4D8A-A02F-6EAC6B535F14}
AppName=Flightfolio
AppVersion={#AppVersion}
LicenseFile=..\EULA.txt
DefaultDirName={localappdata}\Programs\Flightfolio
DefaultGroupName=Flightfolio
PrivilegesRequired=lowest
OutputDir=output
OutputBaseFilename=Flightfolio-Setup-{#AppVersion}
SetupIconFile=flightfolio.ico
UninstallDisplayIcon={app}\Flightfolio.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked
Name: "startmenuicon"; Description: "Create a Start menu shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "dist\Flightfolio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\EULA.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\VERSION.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Flightfolio"; Filename: "{app}\Flightfolio.exe"; Tasks: startmenuicon
Name: "{autodesktop}\Flightfolio"; Filename: "{app}\Flightfolio.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Flightfolio.exe"; Description: "Launch Flightfolio"; Flags: nowait postinstall skipifsilent

[Code]
function InitializeSetup(): Boolean;
var
  Key, Version, Uninstaller: String;
  ResultCode: Integer;
begin
  Result := True;
  Key := 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#AppGuid}_is1';
  if RegQueryStringValue(HKCU, Key, 'DisplayVersion', Version) then
  begin
    if Version = '{#AppVersion}' then
    begin
      if not WizardSilent then
        MsgBox('Flightfolio ' + Version + ' is already installed. Setup will repair it by reinstalling its files.', mbInformation, MB_OK);
    end
    else if not WizardSilent then
    begin
      if MsgBox('Flightfolio ' + Version + ' is already installed. Remove it before installing {#AppVersion}?' + #13#10 + #13#10 + 'Choose No to install over it.', mbConfirmation, MB_YESNO) = IDYES then
      begin
        if not RegQueryStringValue(HKCU, Key, 'UninstallString', Uninstaller) then
        begin
          MsgBox('The existing uninstaller could not be found. Setup cannot remove the existing version.', mbError, MB_OK);
          Result := False;
          exit;
        end;
        if not Exec(RemoveQuotes(Uninstaller), '/SILENT /NORESTART', '', SW_SHOWNORMAL, ewWaitUntilTerminated, ResultCode) then
        begin
          MsgBox('Could not start the existing uninstaller.', mbError, MB_OK);
          Result := False;
        end
        else if ResultCode <> 0 then
        begin
          MsgBox('The existing uninstaller did not complete successfully.', mbError, MB_OK);
          Result := False;
        end;
      end;
    end;
  end;
end;
; Inno Setup script for the ATEM Graphics Windows installer.
;
; Build the app first (build-windows.bat writes dist\ATEMGraphics), then:
;   iscc /DAppVersion=1.0.0 packaging\windows\atem-graphics.iss
; The installer is written to dist\release\ATEMGraphics-<version>-windows-setup.exe.

#ifndef AppVersion
  #define AppVersion "0.0.0-dev"
#endif

#define AppName "ATEM Graphics"
#define AppExe "ATEMGraphics.exe"
#define RepoRoot "..\.."

[Setup]
; Keep AppId fixed: Windows uses it to find the existing install on upgrade.
AppId={{D3CB969D-8D34-4034-978E-5392A0A1BA34}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=ATEM Graphics contributors
AppPublisherURL=https://github.com/konf1ikt/atem-graphics
AppSupportURL=https://github.com/konf1ikt/atem-graphics/issues
AppUpdatesURL=https://github.com/konf1ikt/atem-graphics/releases
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
; Installs for the current user without an admin prompt; the user can
; choose "install for all users" instead, which asks for admin rights.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
SetupIconFile={#RepoRoot}\assets\icon\atem-graphics.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
OutputDir={#RepoRoot}\dist\release
OutputBaseFilename=ATEMGraphics-{#AppVersion}-windows-setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#RepoRoot}\dist\ATEMGraphics\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; Remove the previous version's bundled libraries before copying the new ones.
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

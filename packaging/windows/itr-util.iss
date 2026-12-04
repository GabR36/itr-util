; Script do Inno Setup para o ITR Util.
; Normalmente chamado por build-windows.ps1, que passa /DVersao=<versão do itr-util.spec>.

#ifndef Versao
  #define Versao "0.0.0"
#endif

[Setup]
AppId={{6E5CE148-2688-429E-A7B5-30F40FCA48D3}
AppName=ITR Util
AppVersion={#Versao}
AppVerName=ITR Util {#Versao}
DefaultDirName={autopf}\ITR Util
DefaultGroupName=ITR Util
DisableProgramGroupPage=yes
LicenseFile=..\..\LICENSE
OutputDir=..\..\build\windows
OutputBaseFilename=ITR-Util-{#Versao}-setup
SetupIconFile=itr-util.ico
UninstallDisplayIcon={app}\ITR-Util.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequiredOverridesAllowed=dialog

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\..\build\windows\dist\ITR-Util\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\..\build\windows\dist\itr-util.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"

[Icons]
Name: "{autoprograms}\ITR Util"; Filename: "{app}\ITR-Util.exe"
Name: "{autodesktop}\ITR Util"; Filename: "{app}\ITR-Util.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ITR-Util.exe"; Description: "{cm:LaunchProgram,ITR Util}"; Flags: nowait postinstall skipifsilent

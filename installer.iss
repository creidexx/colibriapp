#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{E5617B49-0143-4E78-B95E-02218BEB21D2}
AppName=COLIBRIAPP
AppVersion={#AppVersion}
AppPublisher=COLIBRIAPP
DefaultDirName={autopf}\ColibriApp
DefaultGroupName=COLIBRIAPP
OutputDir=dist\installer
OutputBaseFilename=ColibriApp_Setup_{#AppVersion}
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
Uninstallable=yes
CloseApplications=force
RestartApplications=no
WizardStyle=modern
Compression=lzma2
SolidCompression=yes

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"; Flags: unchecked

[Files]
Source: "dist\ColibriApp\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\COLIBRIAPP"; Filename: "{app}\ColibriApp.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\COLIBRIAPP"; Filename: "{app}\ColibriApp.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\ColibriApp.exe"; Description: "Iniciar COLIBRIAPP"; Flags: nowait postinstall skipifsilent

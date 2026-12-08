#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif
#ifndef SourceDir
  #define SourceDir "dist\RSReader"
#endif
#ifndef OutputDir
  #define OutputDir "release"
#endif
#ifndef ProjectDir
  #define ProjectDir "."
#endif

[Setup]
AppId={{A9E0B398-31EF-4F42-AAC2-9202A0EC1A42}
AppName=RS Reader
AppVersion={#AppVersion}
AppPublisher=RS Reader contributors
DefaultDirName={localappdata}\Programs\RS Reader
DefaultGroupName=RS Reader
UninstallDisplayIcon={app}\RSReader.exe
OutputDir={#OutputDir}
OutputBaseFilename=RS-Reader-Setup-{#AppVersion}-Windows-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64
LicenseFile={#ProjectDir}\LICENSE
CloseApplications=force
RestartApplications=no

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el escritorio"; GroupDescription: "Accesos directos:"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\RS Reader"; Filename: "{app}\RSReader.exe"
Name: "{autodesktop}\RS Reader"; Filename: "{app}\RSReader.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\RSReader.exe"; Description: "Abrir RS Reader"; Flags: postinstall nowait skipifsilent

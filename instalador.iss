; Script do Inno Setup 6 - gera OBD-Studio-Brasil-Setup.exe
#define Nome "OBD Studio Brasil"
#define Versao "1.1.0"

[Setup]
AppId={{B7C1E5A4-3F52-4D0B-9E7A-0B5D5C0A1F10}
AppName={#Nome}
AppVersion={#Versao}
AppPublisher=Dallegrave Tecnologia e Informática
DefaultDirName={autopf}\{#Nome}
DefaultGroupName={#Nome}
UninstallDisplayIcon={app}\OBD-Studio-Brasil.exe
SetupIconFile=icone.ico
OutputDir=instalador
OutputBaseFilename=OBD-Studio-Brasil-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktop"; Description: "Criar atalho na Área de Trabalho"; GroupDescription: "Atalhos:"

[Files]
Source: "dist\OBD-Studio-Brasil.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "exemplo_parametros.csv"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#Nome}"; Filename: "{app}\OBD-Studio-Brasil.exe"
Name: "{group}\Desinstalar {#Nome}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#Nome}"; Filename: "{app}\OBD-Studio-Brasil.exe"; Tasks: desktop

[Run]
Filename: "{app}\OBD-Studio-Brasil.exe"; Description: "Abrir {#Nome}"; Flags: nowait postinstall skipifsilent

@echo off
chcp 65001 >nul
echo === OBD Studio Brasil - gerando INSTALADOR ===
call build_windows.bat
if not exist dist\OBD-Studio-Brasil.exe goto fim

set ISCC=
for %%P in ("%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 6\ISCC.exe" "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe") do if exist %%P set ISCC=%%~P

if "%ISCC%"=="" (
  echo Inno Setup nao encontrado. Tentando instalar via winget...
  winget install --id JRSoftware.InnoSetup -e --accept-source-agreements --accept-package-agreements
  for %%P in ("%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 6\ISCC.exe" "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe") do if exist %%P set ISCC=%%~P
)
if "%ISCC%"=="" (
  echo Instale o Inno Setup 6 em https://jrsoftware.org/isdl.php e rode este arquivo de novo.
  goto fim
)
"%ISCC%" instalador.iss
echo.
echo Instalador pronto em: instalador\OBD-Studio-Brasil-Setup.exe
:fim
pause

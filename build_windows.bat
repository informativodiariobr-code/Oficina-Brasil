@echo off
chcp 65001 >nul
echo === OBD Studio Brasil - gerando executavel ===
set PY=python
python --version >nul 2>&1 || set PY=py -3
%PY% --version >nul 2>&1 || goto sempython
%PY% -m pip install --upgrade pip
%PY% -m pip install -r requirements.txt "pyinstaller==5.13.2" || goto erro
%PY% -m PyInstaller --noconfirm --onefile --windowed --icon icone.ico --name "OBD-Studio-Brasil" --collect-submodules serial --collect-submodules bleak --collect-all bleak_winrt app.py || goto erro
echo Executavel: dist\OBD-Studio-Brasil.exe
pause
exit /b 0
:sempython
echo Python nao encontrado. Instale em python.org (marque "Add Python to PATH") ou use o build na nuvem (LEIA-ME).
pause
exit /b 1
:erro
echo Falha na geracao. Copie as mensagens acima para pedir ajuda.
pause
exit /b 1

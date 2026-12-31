@echo off
cd /d "%~dp0"
if not exist configurar.py goto zip
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto deps
set "BASE=py -3"
%BASE% -c "import sys; sys.exit(sys.version_info<(3,10))" >nul 2>&1
if not errorlevel 1 goto venv
set "BASE=python"
%BASE% -c "import sys; sys.exit(sys.version_info<(3,10))" >nul 2>&1
if errorlevel 1 goto sempython
:venv
echo Preparando pela primeira vez...
%BASE% -m venv .venv
if errorlevel 1 goto erro
:deps
"%PY%" -c "import fastapi, uvicorn, openpyxl, reportlab, multipart, cryptography" >nul 2>&1
if not errorlevel 1 goto rodar
echo Baixando componentes (precisa de internet)...
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto erro
:rodar
"%PY%" configurar.py --senha
if errorlevel 1 goto erro
pause
exit /b 0
:zip
echo EXTRAIA o ZIP primeiro: botao direito no arquivo, "Extrair tudo".
pause
exit /b 1
:sempython
echo Python 3.10 ou mais novo nao encontrado.
echo Instale pelo site python.org e marque "Add python.exe to PATH".
pause
exit /b 1
:erro
echo.
echo DEU ERRO. Tire uma foto desta janela e envie.
echo Se a pasta .venv veio de outra tentativa, apague-a e tente de novo.
pause
exit /b 1

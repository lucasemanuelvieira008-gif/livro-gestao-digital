@echo off
cd /d "%~dp0"
echo ATENCAO: este modo permite acesso pela rede local via HTTP.
echo Use somente em Wi-Fi privado e confiavel.
echo NAO exponha a porta 8000 na internet.
echo Para HTTPS e acesso seguro no iPhone, use INICIAR_HTTPS.bat.
pause
if not exist ".venv\Scripts\python.exe" (
  echo Execute INICIAR.bat primeiro para instalar as dependencias.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" configurar.py --rede
pause

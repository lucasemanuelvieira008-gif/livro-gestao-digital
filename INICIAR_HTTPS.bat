@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Execute INICIAR.bat primeiro para instalar as dependencias.
  pause
  exit /b 1
)
echo Consulte o IPv4 do computador com o comando ipconfig.
set /p IP=Digite o IPv4 da rede Wi-Fi (ex.: 192.168.1.20):
".venv\Scripts\python.exe" certificado_local.py "%IP%"
if errorlevel 1 goto erro
echo.
echo Instale o arquivo certificados\ca.crt no iPhone e habilite confianca total.
echo Mantenha o iPhone na mesma rede Wi-Fi.
echo O endereco sera https://%IP%:8000
pause
".venv\Scripts\python.exe" configurar.py --https
pause
exit /b 0
:erro
echo Nao foi possivel gerar o certificado. Confira o IP e a senha da CA.
pause
exit /b 1

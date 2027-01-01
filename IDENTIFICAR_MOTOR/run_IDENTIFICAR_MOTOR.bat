@echo off
REM ===== IDENTIFICAR_MOTOR launcher =====
REM Keep this file inside the IDENTIFICAR_MOTOR folder

REM Ir a la carpeta del proyecto (donde está src\)
cd /d "%~dp0"

REM Usar venv si existe (.venv). Si no, usar Python del sistema.
set "VENV=%~dp0.venv\Scripts\python.exe"
if exist "%VENV%" (
    echo [INFO] Usando entorno virtual: .venv
    "%~dp0.venv\Scripts\activate"
    python src\main.py
) else (
    echo [INFO] No se encontró .venv, usando Python del sistema
    python src\main.py
)

echo.
echo [INFO] Programa finalizado.
pause

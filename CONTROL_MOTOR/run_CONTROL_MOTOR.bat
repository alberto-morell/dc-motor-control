@echo off
REM ===== Lanzador de CONTROL_MOTOR =====
REM Este .bat debe estar en: ...\MOTOR\CONTROL_MOTOR\

setlocal
REM Ir a la carpeta del .bat
pushd "%~dp0"

REM Subir a la raíz del proyecto (MOTOR)
pushd ..

REM Activar venv si existe en la raíz MOTOR (..\CONTROL_MOTOR\.. == MOTOR)
if exist ".venv\Scripts\activate.bat" (
    echo [INFO] Usando entorno virtual: .venv
    call ".venv\Scripts\activate.bat"
) else (
    echo [INFO] No se encontró .venv, usando Python del sistema
)

REM Ejecutar como paquete desde la raíz (MOTOR)
REM Usa 'py -3' si existe, si no 'python'
where py >nul 2>nul
if %ERRORLEVEL%==0 (
    py -3 -m CONTROL_MOTOR.src.main
) else (
    python -m CONTROL_MOTOR.src.main
)

REM Volver a la carpeta original
popd
popd
endlocal

echo.
echo [INFO] Programa finalizado.
pause

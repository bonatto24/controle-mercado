@echo off
title Controle de Mercado
cd /d "%~dp0"

py -3 --version >nul 2>nul
if not errorlevel 1 goto usar_py
python --version >nul 2>nul
if not errorlevel 1 goto usar_python

echo.
echo  O Python nao foi encontrado neste computador.
echo  1. Instale em https://www.python.org/downloads/
echo  2. Na instalacao, marque a opcao "Add python.exe to PATH"
echo  3. Depois de instalar, abra o iniciar.bat de novo.
echo.
pause
exit /b 1

:usar_py
py -3 app.py
goto fim

:usar_python
python app.py

:fim
if errorlevel 1 pause

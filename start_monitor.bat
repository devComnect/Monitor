@echo off
cd /d "%~dp0"
REM Ativa o venv se você tiver
REM call venv\Scripts\activate.bat

REM Inicia o Flask
python app.py
pause

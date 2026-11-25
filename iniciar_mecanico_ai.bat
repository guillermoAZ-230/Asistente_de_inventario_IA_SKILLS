@echo off
title Mecanico AI - Asistente de Taller
echo ==============================================
echo   Iniciando Mecanico AI (Asistente de Taller)
echo ==============================================

cd /d "%~dp0mecanico_ai"

set STREAMLIT_BIN=..\venv\Scripts\streamlit.exe
if not exist "%STREAMLIT_BIN%" (
    set STREAMLIT_BIN=%~dp0venv\Scripts\streamlit.exe
)

"%STREAMLIT_BIN%" run app.py --browser.gatherUsageStats false
pause

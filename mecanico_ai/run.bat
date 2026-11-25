@echo off
title Mecanico AI - Asistente de Taller
echo ==============================================
echo   Iniciando Mecanico AI (Asistente de Taller)
echo ==============================================

:: Cambiar al directorio exacto donde se encuentra este archivo .bat
cd /d "%~dp0"

:: Buscar el ejecutable de streamlit en el entorno virtual
set STREAMLIT_BIN=..\venv\Scripts\streamlit.exe

if not exist "%STREAMLIT_BIN%" (
    set STREAMLIT_BIN=C:\Users\guill\Proyectos\agente_skills_groq\venv\Scripts\streamlit.exe
)

if not exist "%STREAMLIT_BIN%" (
    echo [ERROR] No se encontro el entorno virtual en: %STREAMLIT_BIN%
    echo Intentando ejecutar 'streamlit' global...
    streamlit run app.py --browser.gatherUsageStats false
) else (
    "%STREAMLIT_BIN%" run app.py --browser.gatherUsageStats false
)

pause

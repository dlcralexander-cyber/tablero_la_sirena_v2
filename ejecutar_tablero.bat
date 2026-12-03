@echo off
REM Abre el tablero con doble clic (Windows). Se ubica en esta carpeta, instala lo necesario y ejecuta Streamlit.
cd /d "%~dp0"
python -m pip install -r requirements.txt --quiet --disable-pip-version-check
python -m streamlit run app_streamlit.py
pause

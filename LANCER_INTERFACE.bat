@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
"C:\Users\atlas\anaconda3\python.exe" -m streamlit run interface\app.py
pause

@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 1) Dependances AgentGuard dans le Python d'Anaconda...
"C:\Users\atlas\anaconda3\python.exe" --version
"C:\Users\atlas\anaconda3\python.exe" -m pip install -r requirements.txt
echo.
echo 2) Installation du hook pour TOUS les agents Claude Code de ce PC...
"C:\Users\atlas\anaconda3\python.exe" installer.py
pause

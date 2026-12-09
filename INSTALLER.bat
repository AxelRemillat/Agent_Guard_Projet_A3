@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Installation des dependances AgentGuard dans le Python d'Anaconda...
"C:\Users\atlas\anaconda3\python.exe" --version
"C:\Users\atlas\anaconda3\python.exe" -m pip install -r requirements.txt
pause

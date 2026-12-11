@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
echo 1) Paquet sain : "pip install flask" (attendu : rien ne s'affiche = autorise)
echo {"tool_name":"Bash","tool_input":{"command":"pip install flask"}} | "C:\Users\atlas\anaconda3\python.exe" .claude\hooks\agentguard_hook.py
echo.
echo 2) Nom hallucine : "pip install reqeusts" (attendu : deny)
echo {"tool_name":"Bash","tool_input":{"command":"pip install reqeusts"}} | "C:\Users\atlas\anaconda3\python.exe" .claude\hooks\agentguard_hook.py
echo.
echo 3) Malware : "npm install axios@1.14.1" (attendu : deny)
echo {"tool_name":"Bash","tool_input":{"command":"npm install axios@1.14.1"}} | "C:\Users\atlas\anaconda3\python.exe" .claude\hooks\agentguard_hook.py
echo.
if exist "%USERPROFILE%\.agentguard\erreurs.log" (echo ATTENTION, erreurs : & type "%USERPROFILE%\.agentguard\erreurs.log") else (echo OK : aucune erreur)
echo Les 3 essais sont visibles dans l'interface, onglet "En direct". Bouton "Vider le journal" avant la demo.
pause

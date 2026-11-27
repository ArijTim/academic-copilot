@echo off
REM ===================================================================
REM  Academic Copilot : lance le backend ET le frontend, chacun dans
REM  sa propre fenetre. Double-cliquez sur ce fichier pour demarrer.
REM  Pour tout arreter : fermez les deux fenetres (ou Ctrl+C dedans).
REM ===================================================================
cd /d "%~dp0"

echo Demarrage du backend (API, port 8000)...
start "Academic Copilot - BACKEND (ne pas fermer)" cmd /k "cd /d "%~dp0backend" && uv run uvicorn app.main:app --reload --port 8000"

echo Demarrage du frontend (interface, port 5173)...
start "Academic Copilot - FRONTEND (ne pas fermer)" cmd /k "cd /d "%~dp0frontend" && npm run dev"

REM On laisse quelques secondes aux serveurs pour demarrer, puis on ouvre le navigateur.
timeout /t 6 /nobreak >nul
start "" http://localhost:5173

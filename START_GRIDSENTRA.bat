@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call SETUP_GRIDSENTRA.bat
if not exist ".venv\Scripts\python.exe" goto fail
.venv\Scripts\python.exe -m pip install -r requirements-web.txt
if errorlevel 1 goto fail
.venv\Scripts\python.exe start_professional.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo GridSentra Professional startup failed. See error above. No legacy fallback.
pause
exit /b 1

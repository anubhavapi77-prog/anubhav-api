@echo off

cd /d "%~dp0"

echo ========================================
echo        ANUBHAV API STARTING...
echo ========================================
echo.

".venv\Scripts\python.exe" -m uvicorn main:app --reload

pause
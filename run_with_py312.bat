@echo off
setlocal
cd /d "%~dp0"

set PYTHON="C:\Users\HP\AppData\Local\Programs\Python\Python312\python.exe"

echo Found Python: %PYTHON%

if not exist .venv (
    echo Creating virtual environment...
    %PYTHON% -m venv .venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create venv.
        pause
        exit /b 1
    )
)

echo Activating virtual environment...
call .venv\Scripts\activate

echo Installing dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)

echo Installing Playwright browsers...
playwright install

echo Starting Cypher...
python src/main.py
pause

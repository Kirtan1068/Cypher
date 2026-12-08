@echo off
setlocal

echo Checking for Python...

:: Check known paths including WindowsApps
set "PYTHON_CANDIDATES=%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe" "C:\Python314\python.exe" "C:\Python313\python.exe"

python --version >nul 2>&1
if %errorlevel% equ 0 (
    set PYTHON=python
    goto :FOUND
)

py --version >nul 2>&1
if %errorlevel% equ 0 (
    set PYTHON=py
    goto :FOUND
)

for %%P in (%PYTHON_CANDIDATES%) do (
    if exist %%P (
        set PYTHON=%%P
        goto :FOUND
    )
)

echo [ERROR] Python not found!
exit /b 1

:FOUND
echo Found Python: %PYTHON%

if not exist .venv (
    echo Creating virtual environment...
    %PYTHON% -m venv .venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create venv.
        exit /b 1
    )
)

echo Activating virtual environment...
call .venv\Scripts\activate
if %errorlevel% neq 0 (
    echo [ERROR] Failed to activate venv.
    exit /b 1
)

echo Installing dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies.
    exit /b 1
)

echo Installing Playwright browsers...
playwright install
if %errorlevel% neq 0 (
    echo [WARNING] Playwright install had issues, continuing...
)

echo Starting Cypher...
python src/main.py
pause

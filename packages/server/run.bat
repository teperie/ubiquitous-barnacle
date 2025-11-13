@echo off
echo ====================================
echo Upbit Trading Bot
echo ====================================
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies if needed
echo Checking dependencies...
pip install -r requirements.txt --quiet

REM Create data directories
if not exist "data\" mkdir data
if not exist "data\logs\" mkdir data\logs

echo.
echo Starting server...
echo Server will run on http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo.

python main.py

pause

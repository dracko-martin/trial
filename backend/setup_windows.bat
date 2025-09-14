@echo off
echo ================================
echo  Ocean Analytics - Setup Script
echo ================================

REM Step 1: Create virtual environment if it doesn't exist
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

REM Step 2: Activate virtual environment
call venv\Scripts\activate.bat

REM Step 3: Install requirements
echo Installing dependencies...
pip install --upgrade pip
pip install -r requirements.txt

REM Step 4: Run migrations
echo Applying database migrations...
python manage.py migrate

REM Step 5: Run server
echo Starting Django server on http://127.0.0.1:8000
python manage.py runserver

pause

@echo off
setlocal
title CricMind AI - Local Launcher

echo ==================================================
echo   Starting CricMind AI (Module 1)
echo ==================================================

if not exist "backend\venv\Scripts\activate.bat" (
    echo [ERROR] Python virtual environment not found at backend\venv.
    echo Run: cd backend ^&^& python -m venv venv ^&^& venv\Scripts\activate ^&^& pip install -r requirements.txt
    pause
    exit /b 1
)

if not exist "frontend\node_modules" (
    echo [ERROR] Frontend node_modules not found.
    echo Run: cd frontend ^&^& npm install
    pause
    exit /b 1
)

echo [1/2] Starting FastAPI backend on http://localhost:8000 ...
start "CricMind AI Backend (FastAPI)" cmd /k "cd /d "%~dp0backend" && call venv\Scripts\activate.bat && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"

echo [2/2] Starting Next.js frontend on http://localhost:3000 ...
start "CricMind AI Frontend (Next.js)" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo Both services are launching in separate windows:
echo   - Backend Health : http://localhost:8000/api/health
echo   - Backend Docs   : http://localhost:8000/docs
echo   - Frontend App   : http://localhost:3000
echo.
endlocal

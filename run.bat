@echo off
echo ==========================================================
echo Starting KrishiKalyan Development Servers...
echo ==========================================================

:: 1. Launch FastAPI Backend
echo Starting Backend API Server (FastAPI on Port 8000)...
start "KrishiKalyan Backend" cmd /c "echo Backend Server starting... && call .venv\Scripts\activate && cd backend && python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload"

:: 2. Launch Vite Frontend
echo Starting Frontend Dev Server (Vite on Port 5173)...
start "KrishiKalyan Frontend" cmd /c "echo Frontend Server starting... && cd frontend && npm run dev"

echo.
echo Development environment initialized!
echo  - Backend API: http://127.0.0.1:8000
echo  - Frontend Dashboard: http://localhost:5173
echo.
echo Close the spawned Command Prompt windows to stop the servers.
echo ==========================================================
pause

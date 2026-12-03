@echo off
REM Run from inside japa_api\ . First time: python -m venv venv ^& venv\Scripts\activate ^& pip install -r requirements.txt
call venv\Scripts\activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001

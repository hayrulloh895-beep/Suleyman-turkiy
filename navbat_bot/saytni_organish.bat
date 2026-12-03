@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Saytni o'rgatish
if not exist ".venv\Scripts\python.exe" (
    echo [XATO] Avval start.bat ni bir marta ishga tushiring.
    pause
    exit /b
)
".venv\Scripts\python.exe" -m bot.qoldau.explore
echo.
pause

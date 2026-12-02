@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Chegara navbat boti

if not exist ".env" (
    echo.
    echo [XATO] .env fayli topilmadi. U shu papkada bo'lishi kerak.
    echo.
    pause
    exit /b
)

findstr /c:"BU_YERGA" ".env" >nul
if not errorlevel 1 (
    echo.
    echo [DIQQAT] .env fayliga hali token va ID yozilmagan.
    echo Hozir Notepad ochiladi: BU_YERGA... degan joylarni o'zingiznikiga almashtiring,
    echo Ctrl+S bilan saqlang, Notepad'ni yoping va start.bat ni qayta bosing.
    echo.
    start notepad ".env"
    pause
    exit /b
)

if not exist ".venv\installed.ok" (
    echo.
    echo === Birinchi ishga tushirish: kerakli dasturlar o'rnatilmoqda, 1-3 daqiqa kuting ===
    echo.
    if not exist ".venv\Scripts\python.exe" (
        py -V:3.12 -m venv .venv 2>nul
        if not exist ".venv\Scripts\python.exe" python -m venv .venv
    )
    if not exist ".venv\Scripts\python.exe" (
        echo [XATO] Python topilmadi. Python 3.12 o'rnatilganini tekshiring.
        pause
        exit /b
    )
    ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
    if errorlevel 1 (
        echo.
        echo [XATO] O'rnatishda muammo bo'ldi. Internetni tekshirib, start.bat ni qayta bosing.
        pause
        exit /b
    )
    echo ok> ".venv\installed.ok"
)

echo.
echo === Bot ishga tushmoqda. Bu oynani YOPMANG - yopilsa bot to'xtaydi ===
echo.
".venv\Scripts\python.exe" -m bot.main
echo.
echo Bot to'xtadi.
pause

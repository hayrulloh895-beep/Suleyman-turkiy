@echo off
chcp 65001 >nul
rem Kompyuter yoqilganda bot o'zi ishga tushadigan qiladi
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "LAUNCHER=%STARTUP%\navbat_bot_avtostart.bat"
> "%LAUNCHER%" echo @echo off
>> "%LAUNCHER%" echo start "Navbat bot" /min "%~dp0start.bat"
if not exist "%LAUNCHER%" (
    echo [XATO] Avtostart yozilmadi.
    pause
    exit /b
)
echo.
echo Tayyor! Endi kompyuter yoqilganda bot o'zi ishga tushadi.
echo Botni hozir ishga tushirish uchun start.bat ni bosing.
echo O'chirish uchun: avtostart_ochirish.bat
echo.
echo MUHIM: kompyuter uxlab qolmasin - Sozlamalar ^> Tizim ^> Quvvat ^> Uyqu: Hech qachon
echo.
pause

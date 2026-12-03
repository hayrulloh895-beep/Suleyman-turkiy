@echo off
chcp 65001 >nul
echo Kompyuter zaryadkada turganda uxlamaydigan qilinmoqda...
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0
powercfg /setactive SCHEME_CURRENT
echo.
echo Tayyor! Zaryadka ulangan paytda:
echo  - kompyuter uxlab qolmaydi
echo  - noutbuk qopqog'ini yopsangiz ham bot ishlayveradi
echo Ekran o'chib qolishi mumkin - bu normal, bot ishlayveradi.
echo.
pause

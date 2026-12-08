@echo off
title Installeren - samengestelde stalen ligger
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
    echo.
    echo  Python is niet gevonden op deze laptop.
    echo  Installeer Python via https://www.python.org/downloads/
    echo  BELANGRIJK: vink "Add python.exe to PATH" aan tijdens de installatie.
    echo  Daarna dit bestand opnieuw dubbelklikken.
    echo.
    start https://www.python.org/downloads/
    pause
    exit /b 1
)
echo Benodigde pakketten installeren...
python -m pip install --user -r requirements.txt
if errorlevel 1 (
    echo Installatie mislukt, zie de melding hierboven.
    pause
    exit /b 1
)
echo.
echo  Klaar! Dubbelklik nu op Start_website.bat
echo.
pause

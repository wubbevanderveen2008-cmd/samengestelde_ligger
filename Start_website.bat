@echo off
title Doorsnede calculator - Python
cd /d "%~dp0"
python doorsnede_app.py
if errorlevel 1 pause

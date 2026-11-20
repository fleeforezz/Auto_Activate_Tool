@echo off
title Kich hoat qua dien thoai
cd /d "%~dp0"
if exist "KichHoat_Windows.exe" (
    start "" "KichHoat_Windows.exe"
    exit
)
python main.py
exit

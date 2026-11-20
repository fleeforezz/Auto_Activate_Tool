@echo off
title Build Executable (.exe)
cd /d "%~dp0"
echo ==============================================================
echo           DANG DONG GOI UNG DUNG THANH FILE .EXE
echo ==============================================================
echo.
python -m PyInstaller --onefile --noconsole --name "KichHoat_Windows" --icon "app_icon.ico" --add-data "app_icon.ico;." --uac-admin main.py
if %errorlevel% equ 0 (
    copy /Y "dist\KichHoat_Windows.exe" "KichHoat_Windows.exe"
    echo.
    echo ==============================================================
    echo [THANH CONG] File KichHoat_Windows.exe da duoc tao thanh cong!
    echo ==============================================================
) else (
    echo [LOI] Khong the bien dich file.
)
pause

@echo off
setlocal
title Installer - Lima Telor Ceplok
set "APPNAME=Lima Telor Ceplok"
if "%LTC_DEST%"=="" (set "DEST=%LOCALAPPDATA%\Programs\LimaTelorCeplok") else (set "DEST=%LTC_DEST%")

echo ===================================================
echo     INSTALLER - %APPNAME% (Coffee Audit)
echo ===================================================
echo.
echo Lokasi install : %DEST%
echo (Tidak membutuhkan hak admin / tidak ada dialog UAC)
echo.
if not exist "%~dp0main.exe" (
    echo [ERROR] main.exe tidak ditemukan di folder ini!
    echo Pastikan SEMUA file hasil extract berada di folder yang sama,
    echo lalu jalankan INSTALL.bat dari folder tersebut.
    pause
    exit /b 1
)

taskkill /F /IM main.exe >nul 2>&1

echo [1/3] Menyalin file aplikasi...
robocopy "%~dp0." "%DEST%" /E /XF "%~dp0INSTALL.bat" "%~dp0make-shortcuts.ps1" /NFL /NDL /NJH /NJS >nul
if %errorLevel% GEQ 8 (
    echo [ERROR] Gagal menyalin file. Tutup aplikasi yang sedang berjalan
    echo         dan pastikan antivirus tidak memblokir, lalu coba lagi.
    pause
    exit /b 1
)

echo [2/3] Membuat shortcut Desktop dan Start Menu...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0make-shortcuts.ps1" -Dest "%DEST%" -AppName "%APPNAME%" >nul 2>&1
if not "%errorLevel%"=="0" (
    echo [PERINGATAN] Shortcut gagal dibuat. Aplikasi tetap bisa dijalankan
    echo              langsung dari: %DEST%\main.exe
)

echo [3/3] Selesai!
echo.
echo ===================================================
echo   INSTALASI BERHASIL!
echo   "%APPNAME%" kini tersedia di Desktop dan Start Menu.
echo   Untuk menghapus: Start Menu ^> %APPNAME% ^> Uninstall
echo ===================================================
pause
endlocal

@echo off
setlocal
title Uninstall - Lima Telor Ceplok
set "APPNAME=Lima Telor Ceplok"
if "%LTC_DEST%"=="" (set "DEST=%LOCALAPPDATA%\Programs\LimaTelorCeplok") else (set "DEST=%LTC_DEST%")

echo ===================================================
echo     UNINSTALL - %APPNAME%
echo ===================================================
echo.
echo PERINGATAN: Database dan seluruh data pengguna tersimpan
echo di dalam folder aplikasi. Uninstall akan MENGHAPUS SEMUANYA.
echo.
choice /C YN /M "Lanjutkan uninstall? (Y = Ya, N = Batal)"
if errorlevel 2 goto :cancel

taskkill /F /IM main.exe >nul 2>&1

echo Menghapus shortcut...
powershell -NoProfile -Command "Remove-Item -LiteralPath ([Environment]::GetFolderPath('Desktop') + '\%APPNAME%.lnk') -ErrorAction SilentlyContinue; Remove-Item -LiteralPath ([Environment]::GetFolderPath('StartMenu') + '\Programs\%APPNAME%') -Recurse -Force -ErrorAction SilentlyContinue" >nul 2>&1

echo Menghapus file aplikasi...
(goto) 2>nul & rmdir /s /q "%DEST%"
exit

:cancel
echo.
echo Dibatalkan. Tidak ada yang dihapus.
pause
endlocal

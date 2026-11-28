@echo off
:: ========================================================
:: BUILD RELEASE - Lima Telor Ceplok (Coffee Audit)
:: Membuat paket distribusi siap kirim (satu file zip):
::   release\LimaTelorCeplok-<versi>-portable.zip
::   berisi: aplikasi + notis lisensi + auto-installer INSTALL.bat
:: Prasyarat: build-server.bat sudah dijalankan sukses
::            (Build_Output\main.dist\main.exe tersedia)
:: ========================================================
setlocal

echo ===================================================
echo     BUILD RELEASE - Lima Telor Ceplok
echo ===================================================

if not exist "Build_Output\main.dist\main.exe" (
    echo [ERROR] Hasil build belum ada!
    echo Jalankan build-server.bat terlebih dahulu, lalu jalankan script ini.
    pause
    exit /b 1
)

:: --- Baca versi otomatis dari version.json (generation + revision) ---
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "(Get-Content 'version.json' -Raw | ConvertFrom-Json).generation"`) do set "GEN=%%i"
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "(Get-Content 'version.json' -Raw | ConvertFrom-Json).revision"`) do set "REV=%%i"
set "VERSION=%GEN%-%REV%"
if "%VERSION%"=="-" set "VERSION=unknown"

echo Versi terdeteksi: %VERSION%

:: --- Pastikan notis lisensi tersalin ke folder distribusi ---
if exist "licenses" (
    echo Menyalin notis lisensi pihak ketiga...
    xcopy /E /I /Y "licenses" "Build_Output\main.dist\licenses" >nul 2>&1
)

:: --- Pastikan file auto-installer tersedia ---
if not exist "installer\INSTALL.bat" (
    echo [ERROR] installer\INSTALL.bat tidak ditemukan!
    pause
    exit /b 1
)
if not exist "installer\UNINSTALL.bat" (
    echo [ERROR] installer\UNINSTALL.bat tidak ditemukan!
    pause
    exit /b 1
)
if not exist "installer\make-shortcuts.ps1" (
    echo [ERROR] installer\make-shortcuts.ps1 tidak ditemukan!
    pause
    exit /b 1
)

if not exist "release" mkdir "release"

echo.
echo Membuat paket ZIP distribusi (aplikasi + lisensi + installer)...
powershell -NoProfile -Command "Compress-Archive -Path 'Build_Output\main.dist\*','installer\INSTALL.bat','installer\UNINSTALL.bat','installer\make-shortcuts.ps1' -DestinationPath 'release\LimaTelorCeplok-%VERSION%-portable.zip' -Force"
if %errorLevel% == 0 (
    echo [OK] release\LimaTelorCeplok-%VERSION%-portable.zip
) else (
    echo [ERROR] Gagal membuat zip distribusi!
    pause
    exit /b 1
)

echo.
echo ===================================================
echo SELESAI! File siap dibagikan ke user:
dir /b release
echo.
echo Cara pakai untuk user:
echo   1. Extract SEMUA isi zip ke satu folder
echo   2. Klik 2x INSTALL.bat
echo   3. Aplikasi terpasang + shortcut Desktop dan Start Menu
echo ===================================================
pause
endlocal

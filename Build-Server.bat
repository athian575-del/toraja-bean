@echo off
setlocal
cd /d "%~dp0"
:: ========================================================
:: COFFEE AUDIT - SECURE COMPILER SCRIPT (BATCH VERSION)
:: ========================================================
echo ===================================================
echo      COFFEE AUDIT - SECURE COMPILER SCRIPT         
echo ===================================================
echo Metode: Nuitka (Native Machine Code Compilation)
echo.

echo [1/4] Mengecek prasyarat Node.js...
node -v >nul 2>&1
if %errorLevel% == 0 (
    echo [OK] Node.js terdeteksi.
) else (
    echo [ERROR] Node.js tidak ditemukan! Silakan install dari https://nodejs.org/
    pause
    exit /b 1
)

echo.
echo [2/4] Mengecek prasyarat Python...
python --version >nul 2>&1
if %errorLevel% == 0 (
    echo [OK] Python terdeteksi.
) else (
    echo [ERROR] Python tidak ditemukan! Silakan install dari https://www.python.org/downloads/
    pause
    exit /b 1
)

echo.
echo [3/4] Melakukan Build Frontend (React/Vite)...
if not exist "frontend-v2" (
    echo [ERROR] Folder frontend-v2 tidak ditemukan!
    pause
    exit /b 1
)
cd frontend-v2
echo Menginstall NPM dependencies...
call npm install
if %errorLevel% neq 0 (
    echo [ERROR] npm install gagal! Silakan periksa log error npm di atas.
    cd ..
    pause
    exit /b 1
)
echo Mem-build production frontend...
call npm run build
if %errorLevel% neq 0 (
    echo [ERROR] npm run build gagal! Silakan periksa log error Vite di atas.
    cd ..
    pause
    exit /b 1
)
cd ..
if not exist "frontend-v2\dist\index.html" (
    echo [ERROR] File frontend-v2\dist\index.html tidak ditemukan setelah build!
    pause
    exit /b 1
)

echo.
echo [4/4] Menginstall Library Nuitka dan Memulai Kompilasi Native C...
echo Proses ini mungkin membutuhkan waktu agak lama, harap bersabar.

python -m pip install -r requirements.txt
if %errorLevel% neq 0 (
    echo [ERROR] Gagal menginstall dependencies dari requirements.txt!
    pause
    exit /b 1
)
python -m pip install nuitka
if %errorLevel% neq 0 (
    echo [ERROR] Gagal menginstall Nuitka!
    pause
    exit /b 1
)

if exist "Build_Output" (
    echo.
    echo Menyiapkan folder Build_Output...
    taskkill /F /IM main.exe >nul 2>&1
    attrib -r "Build_Output\*" /s /d >nul 2>&1
    if exist "Build_Output\main.dist\version.json" del /f /q "Build_Output\main.dist\version.json" >nul 2>&1
)

echo.
echo Menjalankan Nuitka Compiler...
python -m nuitka --standalone --lto=yes ^
    --windows-console-mode=disable ^
    --enable-plugin=tk-inter ^
    --include-data-dir="frontend-v2/dist=frontend-v2/dist" ^
    --include-data-dir="migrations=migrations" ^
    --include-data-dir="config=config" ^
    --include-data-dir="configdb=configdb" ^
    --include-data-dir="PANDUAN=PANDUAN" ^
    --include-data-dir="TEMPLATES=TEMPLATES" ^
    --include-data-dir="MANUAL_BOOKS=MANUAL_BOOKS" ^
    --include-data-file="version.json=version.json" ^
    --assume-yes-for-downloads ^
    --output-dir="Build_Output" ^
    main.py

if %ERRORLEVEL% EQU 0 goto success
goto failed

:success
attrib -r "Build_Output\*" /s /d >nul 2>&1
if exist "licenses" (
    echo Menyalin notis lisensi pihak ketiga ke folder distribusi...
    xcopy /E /I /Y "licenses" "Build_Output\main.dist\licenses" >nul 2>&1
)
if exist "TEMPLATES" (
    echo Memastikan folder TEMPLATES tersinkronisasi di folder distribusi...
    xcopy /E /I /Y "TEMPLATES" "Build_Output\main.dist\TEMPLATES" >nul 2>&1
)
if exist "MANUAL_BOOKS" (
    echo Memastikan dokumen MANUAL_BOOKS tersinkronisasi di folder distribusi...
    xcopy /E /I /Y "MANUAL_BOOKS" "Build_Output\main.dist\MANUAL_BOOKS" >nul 2>&1
)
if not exist "Build_Output\main.dist\dbx\uploads" (
    mkdir "Build_Output\main.dist\dbx\uploads" >nul 2>&1
)
echo.
echo ===================================================
echo KOMPILASI BERHASIL!
echo Folder aplikasi (distribusi penuh) dapat ditemukan di: Build_Output\main.dist
echo Jalankan file main.exe di dalam folder tersebut.
echo ===================================================
goto end

:failed
echo.
echo Kompilasi Gagal. Silakan periksa log error di atas.
goto end

:end
pause
endlocal

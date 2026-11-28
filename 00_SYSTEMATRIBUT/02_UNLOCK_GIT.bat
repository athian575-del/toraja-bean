@echo off
echo ===================================================
echo [ COFFEE AUDIT ] - MEMBUKA KUNCI UNTUK GIT
echo ===================================================
cd /d "%~dp0\.."
for /F "usebackq eol=# tokens=*" %%A in ("00_SYSTEMATRIBUT\frozen_list.txt") do (
    if exist "%%A" (
        echo Membuka: %%A
        attrib -r "%%A"
    )
)
echo.
echo Selesai! Anda sekarang bisa menjalankan operasi Git.
pause

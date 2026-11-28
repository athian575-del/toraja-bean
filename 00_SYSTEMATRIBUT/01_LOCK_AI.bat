@echo off
echo ===================================================
echo [ COFFEE AUDIT ] - MENGUNCI FILE FROZEN DARI AI
echo ===================================================
cd /d "%~dp0\.."
for /F "usebackq eol=# tokens=*" %%A in ("00_SYSTEMATRIBUT\frozen_list.txt") do (
    if exist "%%A" (
        echo Mengunci: %%A
        attrib +r "%%A"
    )
)
echo.
echo Selesai! AI Agent tidak bisa lagi menimpa file ini.
pause

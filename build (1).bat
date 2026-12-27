@echo off
cd /d "%~dp0"

set PY=py
where py >nul 2>nul || set PY=python

set "SRC=%~1"
if not defined SRC if exist pyatnashki.py set "SRC=pyatnashki.py"
if not defined SRC for %%F in (*.py *.pyw) do set "SRC=%%F"
if not defined SRC for %%F in (*.py.txt) do (
    copy /y "%%F" pyatnashki.py >nul
    set "SRC=pyatnashki.py"
)

if not defined SRC (
    echo Python file not found. This folder is:
    echo %cd%
    echo Files here:
    dir /b
    pause
    exit /b 1
)

echo Building from: %SRC%
%PY% -m pip install pyinstaller || goto error
%PY% -m PyInstaller --onefile --noconsole --clean --name FifteenPuzzlePro "%SRC%" || goto error

echo.
echo DONE: dist\FifteenPuzzlePro.exe
explorer dist
pause
exit /b 0

:error
echo.
echo BUILD FAILED. See the messages above.
pause
exit /b 1

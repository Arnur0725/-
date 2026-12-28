@echo off
chcp 65001 >nul
cd /d "%~dp0"

where g++ >nul 2>nul
if errorlevel 1 (
    echo ОШИБКА: компилятор MinGW g++ не найден.
    echo Установи MinGW-w64 с поддержкой C++17 и добавь папку bin в PATH.
    pause
    exit /b 1
)

echo Сборка FIFTEEN PUZZLE PRO 6.0...
g++ -std=c++17 Main.cpp -o FifteenPuzzlePro.exe -municode -mwindows -lgdi32 -luser32 -lwinmm -static
if errorlevel 1 (
    echo.
    echo СБОРКА НЕ УДАЛАСЬ. Проверь сообщения компилятора выше.
    pause
    exit /b 1
)

echo.
echo ГОТОВО: FifteenPuzzlePro.exe
 echo Теперь запускай FifteenPuzzlePro.exe двойным щелчком.
pause

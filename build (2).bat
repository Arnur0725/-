@echo off
setlocal EnableExtensions
 title FIFTEEN PUZZLE PRO 6.0 - Build Tool
 color 0B
 cd /d "%~dp0"

 echo ============================================================
 echo             FIFTEEN PUZZLE PRO 6.0
 echo                  WINDOWS BUILD TOOL
 echo ============================================================
 echo.
 echo This script compiles Main.cpp into a standalone Windows EXE.
 echo It uses the MinGW-w64 C++ compiler (g++).
 echo.
 echo Project folder : %CD%
 echo Source file    : Main.cpp
 echo Output file    : FifteenPuzzlePro.exe
 echo Language       : C++17
 echo Windows UI     : Win32 API
 echo Build type     : GUI application (no console window)
 echo Linking        : Static runtime libraries
 echo.
 echo ------------------------------------------------------------
 echo [1/4] Checking source file...
 echo ------------------------------------------------------------
 if not exist "Main.cpp" (
     echo ERROR: Main.cpp was not found in this folder.
     echo.
     echo Make sure Main.cpp and build.bat are in the same folder.
     echo Current folder: %CD%
     goto :failed
 )
 echo OK: Main.cpp was found.
 echo.

 echo ------------------------------------------------------------
 echo [2/4] Searching for the MinGW-w64 compiler...
 echo ------------------------------------------------------------
 set "CXX="
 for /f "delims=" %%G in ('where g++ 2^>nul') do if not defined CXX set "CXX=%%G"

 rem Check common MSYS2 installation locations if g++ is not in PATH.
 if not defined CXX if exist "C:\msys64\ucrt64\bin\g++.exe" set "CXX=C:\msys64\ucrt64\bin\g++.exe"
 if not defined CXX if exist "C:\msys64\mingw64\bin\g++.exe" set "CXX=C:\msys64\mingw64\bin\g++.exe"

 if not defined CXX (
     echo ERROR: g++.exe could not be found.
     echo.
     echo Install MSYS2 and the MinGW-w64 GCC compiler.
     echo For the MSYS2 UCRT64 terminal, run:
     echo   pacman -S --needed mingw-w64-ucrt-x86_64-gcc
     echo.
     echo You can either add the compiler's bin folder to PATH,
     echo or install MSYS2 in the default C:\msys64 location.
     goto :failed
 )
 echo Compiler found:
 echo   %CXX%
 echo.
 "%CXX%" --version
 if errorlevel 1 (
     echo ERROR: The compiler was found but could not be started.
     goto :failed
 )
 echo.

 echo ------------------------------------------------------------
 echo [3/4] Building the game...
 echo ------------------------------------------------------------
 echo Command options:
 echo   -std=c++17  Use the C++17 language standard
 echo   -municode   Use the Unicode Windows entry point
 echo   -mwindows   Build a GUI application without a console window
 echo   -lgdi32     Link the Windows GDI graphics library
 echo   -luser32    Link the Windows user interface library
 echo   -lwinmm     Link the Windows multimedia library (sound)
 echo   -static     Link available runtime libraries statically
 echo.
 echo Please wait while the compiler works...
 echo.
 "%CXX%" -std=c++17 -O2 -municode -mwindows "Main.cpp" -o "FifteenPuzzlePro.exe" -lgdi32 -luser32 -lwinmm -static
 if errorlevel 1 (
     echo.
     echo ERROR: Build failed. Read the compiler messages above.
     echo Check that MinGW-w64 is installed correctly and supports C++17.
     goto :failed
 )
 echo.

 echo ------------------------------------------------------------
 echo [4/4] Verifying the output file...
 echo ------------------------------------------------------------
 if not exist "FifteenPuzzlePro.exe" (
     echo ERROR: The compiler reported success, but the EXE was not found.
     goto :failed
 )
 for %%F in ("FifteenPuzzlePro.exe") do echo EXE size: %%~zF bytes
 echo.
 echo ============================================================
 echo                  BUILD SUCCESSFUL!
 echo ============================================================
 echo.
 echo Your game is ready:
 echo   %CD%\FifteenPuzzlePro.exe
 echo.
 echo You can now launch FifteenPuzzlePro.exe by double-clicking it.
 echo You do not need to open the C++ source code to play the game.
 echo.
 echo NOTE: Test the EXE before sharing it with other computers.
 echo If Windows shows a security warning, verify the file's origin.
 echo.
 pause
 exit /b 0

:failed
 echo.
 echo ============================================================
 echo                    BUILD FAILED
 echo ============================================================
 echo Fix the issue shown above, then run build.bat again.
 echo.
 pause
 exit /b 1

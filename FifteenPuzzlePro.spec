# FIFTEEN PUZZLE PRO 6.0
# C++ / Win32 API build specification
#
# This file documents the native C++ build configuration.
# It is NOT a PyInstaller spec file and is not read by the C++ compiler.
# Use build.bat to compile the application with MinGW-w64.

[Project]
name = FifteenPuzzlePro
version = 6.0
source_file = Main.cpp
language = C++
cpp_standard = C++17
platform = Windows
api = Win32 API

[Compiler]
compiler = MinGW-w64 (g++)
optimization = -O2
unicode_entry_point = -municode
windows_gui_subsystem = -mwindows

[Linker]
static_linking = -static
libraries = gdi32, winmm

[Output]
file_name = FifteenPuzzlePro.exe
console_window = disabled
target = standalone Windows application

[Build]
command = g++ -std=c++17 Main.cpp -o FifteenPuzzlePro.exe -O2 -municode -mwindows -lgdi32 -lwinmm -static

[Requirements]
- Windows operating system
- MinGW-w64 toolchain with g++
- Windows SDK headers provided by the MinGW-w64 toolchain

[Application]
- Classic sliding puzzle game (15-puzzle)
- Difficulty levels: 3x3, 4x4, and 5x5
- Keyboard and mouse controls
- Move counter and timer
- Hint system and undo
- Pause and sound effects
- Statistics and victory animation

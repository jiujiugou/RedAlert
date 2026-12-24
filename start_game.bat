@echo off
setlocal
set "GODOT=D:\Godot\Godot_v4.8-stable_mono_win64\Godot_v4.8-stable_mono_win64.exe"
set "PROJECT=%~dp0src\desktop"

if not exist "%GODOT%" (
    echo [ERROR] Godot executable not found: %GODOT%
    exit /b 1
)
if not exist "%PROJECT%\project.godot" (
    echo [ERROR] Godot project not found: %PROJECT%
    exit /b 1
)

echo Starting RedAlert Client...
echo Godot : %GODOT%
echo Project: %PROJECT%
"%GODOT%" --path "%PROJECT%" %*
exit /b %ERRORLEVEL%

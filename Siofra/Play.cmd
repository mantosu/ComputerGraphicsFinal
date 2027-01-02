@echo off
rem Starts the walk to the Ancestor Spirit. W A S D, mouse, Shift; E touches the skull; Esc quits.
rem With Unreal Engine 5.6 and the Content folder it runs in the engine (Scripts\compile.ps1 once). Without them it starts the packed game in Game\Windows,
rem which needs no engine: Scripts\package.ps1 makes it. "Play.cmd packed" always starts the packed game.
setlocal
if "%UE%"=="" set UE=D:\UE_5.6
set PACKED=%~dp0Game\Windows\Siofra.exe
if /i "%~1"=="packed" goto packed
if not exist "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" goto packed
if not exist "%~dp0Content\Maps\L_SiofraJourney.umap" goto packed
if not exist "%~dp0Binaries\Win64\UnrealEditor-Siofra.dll" goto packed
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Siofra.uproject" /Game/Maps/L_SiofraJourney -game -fullscreen -nosplash -log=play.log
exit /b

:packed
if not exist "%PACKED%" goto missing
start "" "%PACKED%" -fullscreen
exit /b

:missing
echo The game itself is not in this repository, it is too big for GitHub.
echo Get Siofra-Windows.zip from https://github.com/mantosu/ComputerGraphicsFinal/releases
echo and unpack it here, so that this file exists:
echo   %PACKED%
echo Then start Play.cmd again. Unreal Engine is not needed.
pause
exit /b 1

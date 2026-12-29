@echo off
rem Starts the walk to the Ancestor Spirit. W A S D, mouse, Shift; E touches the skull; Esc quits. Needs Unreal Engine 5.6 and Scripts\compile.ps1 once.
if "%UE%"=="" set UE=D:\UE_5.6
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Siofra.uproject" /Game/Maps/L_SiofraJourney -game -fullscreen -nosplash -log=play.log

@echo off
setlocal
set SCRIPT=%~dp0omo_switch.py
where python >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Python not found. Install Python 3.8+ and retry.
  pause
  exit /b 1
)
if not "%1"=="" goto :run
echo ==============================================
echo   OMO Switch - oh-my-openagent control
echo ==============================================
echo   off  = disable OMO (build/plan, LITE mode)
echo   on   = enable  OMO (Sisyphus/Atlas, FULL mode)
echo ==============================================
set /p CMD=Type off or on and press Enter: 
goto :check
:run
set CMD=%1
:check
if /i "%CMD%"=="off" goto :off
if /i "%CMD%"=="on"  goto :on
if /i "%CMD%"=="status" goto :status
if /i "%CMD%"=="toggle" goto :toggle
echo [ERROR] Invalid input: %CMD% (only off / on supported)
goto :end
:off
python "%SCRIPT%" off
goto :end
:on
python "%SCRIPT%" on
goto :end
:status
python "%SCRIPT%" status
goto :end
:toggle
python "%SCRIPT%" toggle
:end
pause

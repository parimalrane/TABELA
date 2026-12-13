@echo off
title ASTA Institutional Options Flow
echo ========================================================
echo  INITIALIZING: Institutional Options Flow Engine
echo ========================================================
echo.

REM If the user passes a date argument (e.g. option.bat 09-25-2026), use it. Otherwise guess today.
if "%~1"=="" (
    for /f "usebackq tokens=*" %%i in (`powershell -NoProfile -Command "Get-Date -Format 'MM-dd-yyyy'"`) do set TARGET_DATE=%%i
) else (
    set "TARGET_DATE=%~1"
)

echo [*] Looking for Barchart CSV files for: %TARGET_DATE%

set ACTIVE=%~dp0market_data\options_data\most-active-stock-options-%TARGET_DATE%.csv
set DECOI=%~dp0market_data\options_data\stocks-decrease-change-in-open-interest-%TARGET_DATE%.csv
set INCOI=%~dp0market_data\options_data\stocks-increase-change-in-open-interest-%TARGET_DATE%.csv
set UNUSUAL=%~dp0market_data\options_data\unusual-stock-options-activity-%TARGET_DATE%.csv
set OUT=%~dp0market_data\screener_output\flagged_options_%TARGET_DATE%.txt

set MISSING=
if not exist "%ACTIVE%" (
    echo [!] MISSING: %ACTIVE%
    set MISSING=1
)
if not exist "%DECOI%" (
    echo [!] MISSING: %DECOI%
    set MISSING=1
)
if not exist "%INCOI%" (
    echo [!] MISSING: %INCOI%
    set MISSING=1
)
if not exist "%UNUSUAL%" (
    echo [!] MISSING: %UNUSUAL%
    set MISSING=1
)

if defined MISSING (
    echo.
    echo [ERROR] The 4 required Barchart files were not found in the 'market_data\options_data\' folder!
    echo Please make sure you downloaded them and moved them to %~dp0market_data\options_data\
    echo.
    pause
    exit /b 1
)

echo [*] All 4 files found! Beginning quantitative analysis...
echo.

python "%~dp0options\analyze_flow.py" --active "%ACTIVE%" --decoi "%DECOI%" --incoi "%INCOI%" --unusual "%UNUSUAL%" --out "%OUT%"

echo.
echo [*] PROCESS COMPLETE. Report saved to: %OUT%
pause

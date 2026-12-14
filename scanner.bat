@echo off
title ASTA Algorithmic Screener
set PYTHONPATH=%~dp0
python "%~dp0scanner\scanner.py"
echo.
pause

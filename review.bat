@echo off
set PYTHONPATH=%~dp0
python scripts\review_holdings.py %*
pause

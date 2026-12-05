@echo off
set PYTHONPATH=%~dp0
python scripts\audit_mappings.py %*
pause

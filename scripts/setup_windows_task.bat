@echo off
REM ===============================================================================
REM Farmlytics — Windows Batch Wrapper for Task Scheduler Setup
REM ===============================================================================
powershell -ExecutionPolicy Bypass -File "%~dp0setup_windows_task.ps1"
pause

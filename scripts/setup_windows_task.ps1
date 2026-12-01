<#
===============================================================================
Farmlytics — Windows Task Scheduler Installer (06:00 AM IST Daily)
===============================================================================
Registers a background Windows Scheduled Task named "FarmlyticsDailySync"
that triggers every day at exactly 06:00 AM IST, executing the Python
data synchronization pipeline independently of any browser or web server.
#>

$ProjectDir = (Get-Item $PSScriptRoot).Parent.FullName
$PythonExe = Join-Path $ProjectDir ".venv\Scripts\python.exe"
$ScriptPath = Join-Path $ProjectDir "scripts\run_daily_sync.py"
$TaskName = "FarmlyticsDailySync"

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host "Farmlytics — Configuring Windows Task Scheduler for 06:00 AM IST" -ForegroundColor Cyan
Write-Host "Project Directory: $ProjectDir" -ForegroundColor Gray
Write-Host "Python Executable: $PythonExe" -ForegroundColor Gray
Write-Host "Target Script:     $ScriptPath" -ForegroundColor Gray
Write-Host "=================================================================" -ForegroundColor Cyan

if (-not (Test-Path $PythonExe)) {
    Write-Warning "Python executable not found at $PythonExe. Using system python."
    $PythonExe = "python.exe"
}

# Define scheduled action and trigger
$Action = New-ScheduledTaskAction -Execute $PythonExe -Argument "`"$ScriptPath`"" -WorkingDirectory $ProjectDir
$Trigger = New-ScheduledTaskTrigger -Daily -At "06:00AM"
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30)

# Unregister old task if exists
try {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "Cleared previous scheduled task registration." -ForegroundColor Yellow
} catch {}

# Register new scheduled task
try {
    Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Description "Farmlytics Daily Agricultural Data Synchronization (AGMARKNET, IMD, NASA POWER) at 06:00 AM IST"
    Write-Host "SUCCESS: Windows Scheduled Task '$TaskName' registered successfully!" -ForegroundColor Green
    Write-Host "Trigger time: Everyday at 06:00 AM IST" -ForegroundColor Green
    Write-Host "To test run now, execute: Start-ScheduledTask -TaskName '$TaskName'" -ForegroundColor Cyan
} catch {
    Write-Error "Failed to register scheduled task: $_. Please run PowerShell as Administrator."
}

# Runs Iwenna every weekday. Change the time with: .\schedule.ps1 -At 08:30
# Stop it with: .\schedule.ps1 -Remove
param([string]$At = "07:00", [switch]$Remove)
$ErrorActionPreference = "Stop"
$name = "Iwenna daily run"

if ($Remove) {
    Unregister-ScheduledTask -TaskName $name -Confirm:$false
    Write-Host "The daily run is off."
    return
}

$python = "$PSScriptRoot\iwenna_back\venv\Scripts\pythonw.exe"
if (-not (Test-Path $python)) { throw "Run setup.ps1 first." }

$action = New-ScheduledTaskAction -Execute $python -Argument "-m flask --app main daily-run" -WorkingDirectory "$PSScriptRoot\iwenna_back"
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday, Tuesday, Wednesday, Thursday, Friday -At $At
# If the computer was off or asleep at that time, the run starts when it is back on.
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 4)
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Write-Host "Iwenna will run every weekday at $At, while you are signed in to Windows."

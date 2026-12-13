# Run Tinsel's content worker on this PC every night.
#
#   powershell -ExecutionPolicy Bypass -File deploy\pc-worker\install-schedule.ps1
#   ... -Start 22:30 -Until 07:00     other times (defaults 23:00 and 06:30)
#   ... -Remove                        stop running it every night
#
# Adds a Windows scheduled task "Tinsel overnight worker" for the user signed
# in now. It wakes the PC from sleep to start (if the PC allows wake timers)
# and runs while that user is signed in.

param(
    [string]$Start = "23:00",
    [string]$Until = "06:30",
    [switch]$Remove
)

$ErrorActionPreference = "Stop"
$Name = "Tinsel overnight worker"

if ($Remove) {
    Unregister-ScheduledTask -TaskName $Name -Confirm:$false
    Write-Host "Removed '$Name'."
    exit 0
}

$Script = Join-Path $PSScriptRoot "run-overnight.ps1"
$Action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Minimized -File `"$Script`" -Until $Until"
$Trigger = New-ScheduledTaskTrigger -Daily -At $Start
$Settings = New-ScheduledTaskSettingsSet -WakeToRun -StartWhenAvailable `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Hours 10)

Register-ScheduledTask -TaskName $Name -Action $Action -Trigger $Trigger `
    -Settings $Settings -Force | Out-Null
Write-Host "Done: '$Name' starts every night at $Start and takes no new topics after $Until."

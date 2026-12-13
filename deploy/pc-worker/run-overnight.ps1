# Tinsel's content worker on this PC, from now until the morning.
#
# It writes the topics schools (and Tinsel Independent) are waiting for,
# using the open models in Ollama on this PC: no Cloudflare allowance used.
# The PC stays awake while it runs. Logs: deploy\pc-worker\logs\.
#
#   powershell -ExecutionPolicy Bypass -File deploy\pc-worker\run-overnight.ps1
#   ... -Until 07:00        stop taking new topics at 07:00 (default 06:30)
#   ... -Trial 3            instead, write topic 3 of JSS1 English here
#                           without the server, to measure this PC's speed
#
# Setup: deploy\pc-worker\README.md.

param(
    [string]$Until = "06:30",
    [int]$Trial = 0
)

# "Continue": Python and git write notes to stderr, which "Stop" would treat
# as fatal in Windows PowerShell.
$ErrorActionPreference = "Continue"
$env:PYTHONUNBUFFERED = "1"
$Here = $PSScriptRoot
$Repo = Split-Path -Parent (Split-Path -Parent $Here)
$Python = Join-Path $Repo ".venv\Scripts\python.exe"
$Logs = Join-Path $Here "logs"
New-Item -ItemType Directory -Force -Path $Logs | Out-Null
$Log = Join-Path $Logs ("worker-" + (Get-Date -Format "yyyy-MM-dd-HHmm") + ".log")

function Say([string]$Text) {
    $Line = (Get-Date -Format "HH:mm") + " " + $Text
    Write-Host $Line
    Add-Content -Path $Log -Value $Line
}

Set-Location $Repo

if (-not (Test-Path $Python)) {
    Say "No .venv in $Repo. Follow deploy\pc-worker\README.md first."
    exit 2
}

# Settings: KEY=value lines in worker.env (never committed).
$EnvFile = Join-Path $Here "worker.env"

if (Test-Path $EnvFile) {
    foreach ($Line in Get-Content $EnvFile) {
        if ($Line -match '^\s*([A-Z_]+)\s*=\s*(.*?)\s*$') {
            Set-Item -Path ("Env:" + $Matches[1]) -Value $Matches[2]
        }
    }
}

# Keep the PC awake (not the screen) while this script runs.
Add-Type -Namespace Tinsel -Name Power -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("kernel32.dll")]
public static extern uint SetThreadExecutionState(uint flags);
'@
# ES_CONTINUOUS (0x80000000) + ES_SYSTEM_REQUIRED (0x1)
[Tinsel.Power]::SetThreadExecutionState([uint32]2147483649) | Out-Null

# Latest code. If the pull fails (no internet yet), the copy here is used.
git pull --ff-only 2>&1 | ForEach-Object { Say "git: $_" }
& $Python -m pip install --quiet -e . 2>&1 | ForEach-Object { Say "pip: $_" }

# Ollama must be running (it usually starts with Windows).
try {
    Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop "http://localhost:11434" | Out-Null
} catch {
    Say "Starting Ollama"
    Start-Process -WindowStyle Hidden "ollama" "serve"
    Start-Sleep -Seconds 15
}

if ($Trial -gt 0) {
    Say "Trial: topic $Trial of JSS1 English on this PC"
    & $Python -m tools.generate scheme-topic `
        --scheme curricula\schemes\jss1\english-studies.txt --topic $Trial `
        --draft ollama --review ollama 2>&1 | ForEach-Object { Say $_ }
    Say "Trial finished. The topic and its report are in build\generated\schemes\."
    [Tinsel.Power]::SetThreadExecutionState([uint32]2147483648) | Out-Null
    exit 0
}

if (-not $env:TINSEL_API_URL -or -not $env:TINSEL_WORKER_TOKEN) {
    Say "Fill in deploy\pc-worker\worker.env first (see worker.env.example)."
    exit 2
}

Say "Worker starting; no new topics after $Until"
& $Python -m tools.generate worker --draft ollama --review ollama --until $Until 2>&1 |
    ForEach-Object { Say $_ }
Say "Worker stopped"
[Tinsel.Power]::SetThreadExecutionState([uint32]2147483648) | Out-Null

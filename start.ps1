# Opens Iwenna in the browser. Keep this window open while you use it.
$ErrorActionPreference = "Stop"
$python = "$PSScriptRoot\iwenna_back\venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Run setup.ps1 first." }

# After an update the website has to be built again. Setup does that, and keeps all data.
$site = Get-Item "$PSScriptRoot\iwenna_front\dist\index.html" -ErrorAction SilentlyContinue
$newest = Get-ChildItem "$PSScriptRoot\iwenna_front\src", "$PSScriptRoot\iwenna_front\package-lock.json", "$PSScriptRoot\iwenna_back\requirements.txt" -Recurse -File |
    Sort-Object LastWriteTime | Select-Object -Last 1
if (-not $site -or $newest.LastWriteTime -gt $site.LastWriteTime) {
    Write-Host "Iwenna was updated. Finishing the update first." -ForegroundColor Cyan
    & "$PSScriptRoot\setup.ps1"
}

$mongo = Get-Service MongoDB -ErrorAction SilentlyContinue
if ($mongo -and $mongo.Status -ne "Running") {
    Write-Host "MongoDB is stopped. Open PowerShell as administrator and run: Start-Service MongoDB" -ForegroundColor Yellow
}

Set-Location "$PSScriptRoot\iwenna_back"
Start-Job { Start-Sleep 4; Start-Process "http://localhost:5050" } | Out-Null
& $python main.py

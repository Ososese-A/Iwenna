# Opens Iwenna in the browser. Keep this window open while you use it.
$ErrorActionPreference = "Stop"
$python = "$PSScriptRoot\iwenna_back\venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Run setup.ps1 first." }

$mongo = Get-Service MongoDB -ErrorAction SilentlyContinue
if ($mongo -and $mongo.Status -ne "Running") {
    Write-Host "MongoDB is stopped. Open PowerShell as administrator and run: Start-Service MongoDB" -ForegroundColor Yellow
}

Set-Location "$PSScriptRoot\iwenna_back"
Start-Job { Start-Sleep 4; Start-Process "http://localhost:5050" } | Out-Null
& $python main.py

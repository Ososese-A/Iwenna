# Sets up Iwenna on Windows. It is safe to run again: it only adds what is missing.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Step($text) { Write-Host "`n$text" -ForegroundColor Green }
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what did not work. Read the lines above, then run setup.ps1 again." } }
function Update-Path {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}
function Install($name, $id) {
    Step "Installing $name"
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw "winget is missing. Install 'App Installer' from the Microsoft Store, then run setup.ps1 again."
    }
    winget install --exact --id $id --accept-source-agreements --accept-package-agreements
    Check "Installing $name"
    Update-Path
}
function Find-Python {
    # The py launcher skips the Microsoft Store placeholder that only looks like Python.
    foreach ($version in "3.13", "3.12", "3.14", "3.11") {
        if (Get-Command py -ErrorAction SilentlyContinue) {
            $path = try { & py "-$version" -c "import sys; print(sys.executable)" 2>$null } catch { $null }
            if ($path -and (Test-Path $path)) { return $path }
        }
    }
    return $null
}

# NOTE: STEP 1 - Programs
$python = Find-Python
if (-not $python) {
    Install "Python" "Python.Python.3.13"
    $python = Find-Python
    if (-not $python) { throw "Python is installed, but this window cannot see it yet. Open a new PowerShell window and run setup.ps1 again." }
}
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { Install "Node.js" "OpenJS.NodeJS.LTS" }
if (-not (Get-Service MongoDB -ErrorAction SilentlyContinue)) { Install "MongoDB" "MongoDB.Server" }
$mongo = Get-Service MongoDB -ErrorAction SilentlyContinue
if ($mongo -and $mongo.Status -ne "Running") { Start-Service MongoDB }

# NOTE: STEP 2 - Settings file with its own secret
if (-not (Test-Path .env)) {
    Step "Making the .env file"
    $secret = & $python -c "import secrets; print(secrets.token_hex(32))"
    $lines = (Get-Content .env.example) -replace "^JWT_SECRET_KEY=$", "JWT_SECRET_KEY=$secret"
    # Without the invisible mark that Windows PowerShell puts at the start of a file.
    [IO.File]::WriteAllLines("$PSScriptRoot\.env", $lines)
}

# NOTE: STEP 3 - Backend packages
Step "Installing the backend packages"
if (-not (Test-Path iwenna_back\venv)) { & $python -m venv iwenna_back\venv; Check "Making the Python folder" }
$venv = "$PSScriptRoot\iwenna_back\venv\Scripts\python.exe"
& $venv -m pip install --quiet --disable-pip-version-check -r iwenna_back\requirements.txt
Check "Installing the backend packages"

# NOTE: STEP 4 - Website
Step "Building the website"
Push-Location iwenna_front
try {
    npm.cmd ci --omit=dev --no-fund --no-audit
    Check "Installing the website packages"
    npm.cmd run build
    Check "Building the website"
} finally { Pop-Location }

# NOTE: STEP 5 - AI engine. The models themselves are downloaded in Settings.
Push-Location iwenna_back
try {
    & $venv -m flask --app main check-ai
    if ($LASTEXITCODE -ne 0) {
        Step "Installing the AI engine"
        winget install --exact --id ggml.llamacpp --accept-source-agreements --accept-package-agreements
        Update-Path
        & $venv -m flask --app main check-ai
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Iwenna works, but the AI engine was not found. The README shows how to add it by hand." -ForegroundColor Yellow
        }
    }
} finally { Pop-Location }

Step "Iwenna is ready. Start it with: .\start.ps1"

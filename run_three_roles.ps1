$ErrorActionPreference = 'Stop'

$projectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$baseUrl = 'http://127.0.0.1:8000'
$roles = @('customer', 'mechanic', 'admin')
Set-Location $projectDir

# Find the installed Edge or Chrome executable.
$browserCandidates = @(
    (Join-Path ${env:ProgramFiles(x86)} 'Microsoft\Edge\Application\msedge.exe'),
    (Join-Path $env:ProgramFiles 'Microsoft\Edge\Application\msedge.exe'),
    (Join-Path $env:LOCALAPPDATA 'Microsoft\Edge\Application\msedge.exe'),
    (Join-Path ${env:ProgramFiles(x86)} 'Google\Chrome\Application\chrome.exe'),
    (Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'),
    (Join-Path $env:LOCALAPPDATA 'Google\Chrome\Application\chrome.exe')
)
$browser = $browserCandidates | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $browser) {
    $browserCommand = Get-Command msedge.exe, chrome.exe -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($browserCommand) { $browser = $browserCommand.Source }
}
if (-not $browser) {
    throw 'Could not find Microsoft Edge or Google Chrome. Install one and run this script again.'
}

$python = Join-Path $projectDir '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { $python = 'python' }

# Start one shared Django server if it is not already responding.
$serverReady = $false
try {
    $null = Invoke-WebRequest -Uri $baseUrl -TimeoutSec 2
    $serverReady = $true
} catch { }

if (-not $serverReady) {
    $serverLog = Join-Path $projectDir 'runserver.log'
    $serverErrorLog = Join-Path $projectDir 'runserver-error.log'
    Start-Process -FilePath $python -ArgumentList @('manage.py', 'runserver', '127.0.0.1:8000') -WorkingDirectory $projectDir -RedirectStandardOutput $serverLog -RedirectStandardError $serverErrorLog -WindowStyle Hidden
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        Start-Sleep -Seconds 1
        try {
            $null = Invoke-WebRequest -Uri $baseUrl -TimeoutSec 2
            $serverReady = $true
            break
        } catch { }
    }
}

if (-not $serverReady) {
    Write-Host "Django did not start. Server output: $serverLog and $serverErrorLog" -ForegroundColor Red
    throw 'Check that MySQL is running and migrations are applied, then run the launcher again.'
}

$profileRoot = Join-Path $env:LOCALAPPDATA 'QuickMechanic\BrowserProfiles'
foreach ($role in $roles) {
    $profile = Join-Path $profileRoot $role
    $url = "$baseUrl/login/$role"
    # Start-Process joins argument arrays into one command line. Quote paths
    # explicitly because the Windows user profile path commonly contains spaces.
    $browserArgs = '--user-data-dir="{0}" --new-window "{1}"' -f $profile, $url
    Start-Process -FilePath $browser -ArgumentList $browserArgs | Out-Null
}

Write-Host 'Opened separate customer, mechanic, and admin browser profiles.' -ForegroundColor Green
Write-Host 'Sign in once in each window; each role keeps its own session.'
Read-Host 'Press Enter to close this window'

# Starts Teamlink Social AI on this computer. The first run also creates .env.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Stop-WithMessage([string]$text) {
    Write-Host ''
    Write-Host $text -ForegroundColor Red
    exit 1
}

function New-Secret([int]$bytes) {
    $buffer = New-Object byte[] $bytes
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($buffer)
    return -join ($buffer | ForEach-Object { $_.ToString('x2') })
}

function Test-Docker([string[]]$arguments) {
    # Windows PowerShell turns error output of a program into an exception, so allow it here.
    $ErrorActionPreference = 'Continue'
    & docker @arguments *> $null
    return $LASTEXITCODE -eq 0
}

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Stop-WithMessage 'Docker is not installed. Install Docker Desktop first (docs/SETUP.md, step 1).'
}
if (-not (Test-Docker @('info'))) {
    Stop-WithMessage 'Docker is not running. Open Docker Desktop, wait for "Engine running", then try again.'
}

$envFile = Join-Path $root '.env'
$password = $null
if (-not (Test-Path $envFile)) {
    if (Test-Docker @('volume', 'inspect', 'teamlink-social_postgres')) {
        Stop-WithMessage 'A database from an earlier run exists, but its .env file is missing. Put the old .env back in this folder. Do not delete anything; ask Claude if you cannot find it.'
    }
    do {
        $email = (Read-Host 'Your email address (you will sign in with it)').Trim()
    } until ($email -match '^[^@\s''"$#]+@[^@\s''"$#]+\.[^@\s''"$#]+$')
    $password = New-Secret 10
    $values = @{
        DB_ADMIN_PASSWORD = New-Secret 24
        DB_APP_PASSWORD   = New-Secret 24
        JWT_SECRET        = New-Secret 48
        OWNER_EMAIL       = $email
        OWNER_PASSWORD    = $password
    }
    $lines = Get-Content (Join-Path $root '.env.example') | ForEach-Object {
        $name = ($_ -split '=', 2)[0]
        if ($values.ContainsKey($name)) { "$name=$($values[$name])" } else { $_ }
    }
    # Plain UTF-8 without a byte order mark, which Docker Compose needs.
    [System.IO.File]::WriteAllText($envFile, ($lines -join "`n") + "`n")
}

Write-Host 'Starting. The first run downloads about 2 GB and can take 10 to 20 minutes.'
& docker compose up --build --detach --wait web worker
if ($LASTEXITCODE -ne 0) {
    & docker compose ps --all
    Stop-WithMessage 'Something did not start. Copy the text above and send it to Claude.'
}

Write-Host ''
Write-Host 'Ready: http://localhost:3100' -ForegroundColor Green
if ($password) {
    Write-Host "Email:    $email"
    Write-Host "Password: $password"
    Write-Host 'Sign in, then change this password with "Change password" at the top.'
}
if (-not $env:TL_NO_BROWSER) { Start-Process 'http://localhost:3100' }

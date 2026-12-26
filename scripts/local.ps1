# Shared by start.ps1 and stop.ps1. Everything this app adds to the computer is in .local.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$local = Join-Path $root '.local'
$logs = Join-Path $local 'logs'
$pgData = Join-Path $local 'pgdata'
$tools = Join-Path $local 'env'
$ports = [ordered]@{ web = 3100; workflows = 8233; database = 15432; redis = 16379; temporal = 17233; api = 18000; renderer = 14100 }

function Stop-WithMessage([string]$text) {
    Write-Host ''
    Write-Host $text -ForegroundColor Red
    exit 1
}

function Invoke-Tool([string]$name, [string]$program, [string[]]$arguments) {
    # Windows PowerShell can turn error output of a program into an exception, so allow it here.
    $ErrorActionPreference = 'Continue'
    & $program @arguments | Out-Host
    if ($LASTEXITCODE -ne 0) {
        Stop-WithMessage "$name failed. Copy the text above and send it to Claude."
    }
}

function Get-LocalProcess {
    # The video maker starts small programs from its own folder.
    $folders = $local, (Join-Path $root 'renderer') | ForEach-Object { $_ + [System.IO.Path]::DirectorySeparatorChar }
    Get-Process | Where-Object {
        $path = $_.Path
        $path -and ($folders | Where-Object { $path.StartsWith($_, [System.StringComparison]::OrdinalIgnoreCase) })
    }
}

function Stop-App {
    # Only programs that run from this folder are touched.
    Get-LocalProcess | Where-Object { $_.Name -notlike 'postgres*' } | Stop-Process -Force -ErrorAction SilentlyContinue
    if ((Get-LocalProcess) -and (Test-Path (Join-Path $pgData 'postmaster.pid'))) {
        Invoke-Tool 'Stopping the database' 'pg_ctl' @('stop', '-D', $pgData, '-m', 'fast', '-w', '-s')
    }
}

$env:PATH = @($tools, (Join-Path $tools 'Library\bin'), (Join-Path $tools 'dotnet'), $env:PATH) -join [System.IO.Path]::PathSeparator
$env:DOTNET_ROOT = Join-Path $tools 'dotnet'

# Stops the app. Data stays in .local.
. (Join-Path $PSScriptRoot 'local.ps1')
Stop-App
Write-Host 'Stopped. Your data is kept.' -ForegroundColor Green

# Starts Teamlink Social AI on this computer, without Docker. The first run downloads the
# programs it needs into .local and creates .env. Nothing is installed in Windows itself.
param([string]$OwnerEmail)
. (Join-Path $PSScriptRoot 'local.ps1')
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function New-Secret([int]$bytes) {
    $buffer = New-Object byte[] $bytes
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($buffer)
    return -join ($buffer | ForEach-Object { $_.ToString('x2') })
}

function New-Key {
    # 32 random bytes in base64, as TOKEN_KEY needs them.
    $buffer = New-Object byte[] 32
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($buffer)
    return [Convert]::ToBase64String($buffer)
}

function Save-Download([string]$url, [string]$path, [string]$sha256) {
    if ((Test-Path $path) -and (Get-FileHash $path).Hash -eq $sha256) { return }
    try { Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $path }
    catch { Stop-WithMessage "Could not download $url. Check the internet connection, then run start.bat again. ($_)" }
    if ((Get-FileHash $path).Hash -ne $sha256) {
        Remove-Item $path
        Stop-WithMessage "The file from $url is not the expected one, so it was deleted. Send this message to Claude."
    }
}

function Get-FolderHash([string]$folder, [string[]]$skip) {
    $files = Get-ChildItem $folder | Where-Object { $skip -notcontains $_.Name } |
        ForEach-Object { if ($_.PSIsContainer) { Get-ChildItem -LiteralPath $_.FullName -Recurse -File } else { $_ } }
    return -join ($files | Sort-Object FullName | ForEach-Object { (Get-FileHash -LiteralPath $_.FullName).Hash.Substring(0, 16) })
}

function Test-Stamp([string]$name, [string]$value) {
    $file = Join-Path $local "$name.stamp"
    return (Test-Path $file) -and ([System.IO.File]::ReadAllText($file) -eq $value)
}

function Set-Stamp([string]$name, [string]$value) {
    [System.IO.File]::WriteAllText((Join-Path $local "$name.stamp"), $value)
}

function Test-Port([int]$port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try { $client.Connect('127.0.0.1', $port); return $true } catch { return $false } finally { $client.Dispose() }
}

function Test-Url([string]$url) {
    try { return (Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 5).StatusCode -eq 200 } catch { return $false }
}

function Start-Part([string]$name, [string]$program, [string[]]$arguments, [string]$folder, [scriptblock]$ready) {
    Write-Host "  $name"
    $options = @{
        FilePath               = (Get-Command $program -CommandType Application | Select-Object -First 1).Source
        ArgumentList           = $arguments | ForEach-Object { if ($_ -match '\s') { "`"$_`"" } else { $_ } }
        WorkingDirectory       = $folder
        RedirectStandardOutput = Join-Path $logs "$name.out.log"
        RedirectStandardError  = Join-Path $logs "$name.err.log"
        PassThru               = $true
    }
    if ($env:OS -eq 'Windows_NT') { $options.WindowStyle = 'Hidden' }
    $process = Start-Process @options
    $null = $process.Handle  # keeps the exit code readable
    $limit = (Get-Date).AddSeconds(90)
    while (-not (& $ready)) {
        $failed = $process.HasExited -and $process.ExitCode -ne 0
        if ($failed -or (Get-Date) -gt $limit) {
            Get-ChildItem $logs -Filter "$name.*" | ForEach-Object { Get-Content $_.FullName -Tail 30 } | Out-Host
            Stop-App
            Stop-WithMessage "$name did not start. Copy the text above and send it to Claude."
        }
        Start-Sleep -Milliseconds 500
    }
}

function Invoke-WithoutSecrets([scriptblock]$work) {
    # The web pages and the video maker need no key and no password, so they do not get them.
    $hidden = Get-ChildItem Env: | Where-Object { $_.Name -match '(_KEY|_KEY_ID|_SECRET|_PASSWORD)$' -and $_.Name -ne 'REMOTION_LICENSE_KEY' }
    $hidden | ForEach-Object { Remove-Item "Env:$($_.Name)" }
    try { & $work } finally { $hidden | ForEach-Object { [Environment]::SetEnvironmentVariable($_.Name, $_.Value) } }
}

# 1. Settings
$envFile = Join-Path $root '.env'
$password = $null
if (-not (Test-Path $envFile)) {
    if (Test-Path $pgData) {
        Stop-WithMessage 'A database from an earlier run exists, but its .env file is missing. Put the old .env back in this folder. Do not delete anything; ask Claude if you cannot find it.'
    }
    $valid = '^[^@\s''"$#]+@[^@\s''"$#]+\.[^@\s''"$#]+$'
    while ($OwnerEmail -notmatch $valid) {
        $OwnerEmail = (Read-Host 'Your email address (you will sign in with it)').Trim()
    }
    $password = New-Secret 10
    $values = @{
        DB_ADMIN_PASSWORD     = New-Secret 24
        DB_APP_PASSWORD       = New-Secret 24
        DB_PUBLISHER_PASSWORD = New-Secret 24
        JWT_SECRET            = New-Secret 48
        TOKEN_KEY             = New-Key
        OWNER_EMAIL           = $OwnerEmail
        OWNER_PASSWORD        = $password
    }
    $lines = Get-Content (Join-Path $root '.env.example') | ForEach-Object {
        $name = ($_ -split '=', 2)[0]
        if ($values.ContainsKey($name)) { "$name=$($values[$name])" } else { $_ }
    }
    # Plain UTF-8 without a byte order mark.
    [System.IO.File]::WriteAllText($envFile, ($lines -join "`n") + "`n")
}
else {
    # A new version can need settings that an older .env does not have. Nothing is changed.
    $have = [System.IO.File]::ReadAllLines($envFile) | ForEach-Object { if ($_ -match '^\s*([A-Z][A-Z0-9_]*)\s*=') { $Matches[1] } }
    $made = @{ DB_PUBLISHER_PASSWORD = New-Secret 24; TOKEN_KEY = New-Key }
    $add = Get-Content (Join-Path $root '.env.example') | ForEach-Object {
        if ($_ -match '^([A-Z][A-Z0-9_]*)=' -and $have -notcontains $Matches[1]) {
            if ($made.ContainsKey($Matches[1])) { "$($Matches[1])=$($made[$Matches[1]])" } else { $_ }
        }
    }
    if ($add) {
        $old = [System.IO.File]::ReadAllText($envFile).TrimEnd()
        $text = "$old`n`n# Added by a newer version`n" + ($add -join "`n") + "`n"
        [System.IO.File]::WriteAllText("$envFile.new", $text)
        Move-Item "$envFile.new" $envFile -Force
    }
}
foreach ($line in [System.IO.File]::ReadAllLines($envFile)) {
    if ($line -match '^\s*([A-Z][A-Z0-9_]*)\s*=\s*(.*?)\s*$') {
        [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2])
    }
}
$env:DB_HOST = '127.0.0.1'
$env:DB_PORT = $ports.database
$env:REDIS_URL = "redis://127.0.0.1:$($ports.redis)/0"
$env:TEMPORAL_ADDRESS = "127.0.0.1:$($ports.temporal)"
$env:API_INTERNAL_URL = "http://127.0.0.1:$($ports.api)"
$env:RENDERER_URL = "http://127.0.0.1:$($ports.renderer)"
$env:MEDIA_DIR = Join-Path $local 'media'
$env:PYTHONUTF8 = '1'
$env:PYTHONUNBUFFERED = '1'
$env:NEXT_TELEMETRY_DISABLED = '1'
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'

# 2. Stop an earlier run, then check that no other program uses our ports
$null = New-Item -ItemType Directory -Force $local, $logs
Stop-App
foreach ($name in $ports.Keys) {
    if (Test-Port $ports[$name]) {
        Stop-WithMessage "Port $($ports[$name]) ($name) is used by another program on this computer. Send this message to Claude."
    }
}

# 3. Programs
$lock = Join-Path $PSScriptRoot 'windows-tools.lock'
$lockHash = (Get-FileHash $lock).Hash
if (-not (Test-Stamp 'tools' $lockHash)) {
    Write-Host 'Downloading programs (about 170 MB)...'
    $micromamba = Join-Path $local 'micromamba.exe'
    Save-Download 'https://github.com/mamba-org/micromamba-releases/releases/download/2.10.0-1/micromamba-win-64.exe' $micromamba '6435d25936a58e4c23c83429f5e9d925405929725a10107aa2c6b38527eadb79'
    if (Test-Path $tools) { Remove-Item $tools -Recurse -Force }
    $cache = Join-Path $local 'mamba'
    Invoke-Tool 'Downloading programs' $micromamba @('create', '--yes', '--quiet', '--no-rc', '--root-prefix', $cache, '--prefix', $tools, '--file', $lock)
    Remove-Item $cache -Recurse -Force
    Set-Stamp 'tools' $lockHash
}
$garnet = Join-Path $local 'garnet-2.2.14'
if (-not (Test-Path $garnet)) {
    Write-Host 'Downloading Garnet (about 130 MB)...'
    $package = Join-Path $local 'garnet.zip'
    Save-Download 'https://api.nuget.org/v3-flatcontainer/garnet-server/2.2.14/garnet-server.2.2.14.nupkg' $package 'b887428c87074a0ab8c5646771b28c38d905fd679472aa19d37d4f8eb87127bc'
    Expand-Archive $package "$garnet.new" -Force
    Move-Item (Join-Path "$garnet.new" 'tools/net10.0/any') $garnet
    Remove-Item "$garnet.new" -Recurse -Force
    Remove-Item $package
}
$browser = Join-Path $local 'browser-158.0.8127.2'
if (-not (Test-Path $browser)) {
    Write-Host 'Downloading the browser that draws the videos (about 130 MB)...'
    $package = Join-Path $local 'browser.zip'
    Save-Download 'https://storage.googleapis.com/chrome-for-testing-public/158.0.8127.2/win64/chrome-headless-shell-win64.zip' $package '66548abaeeb064c27879f7f67bc0ebdb8e72488626ceb15a390543dbfae1cb5e'
    Expand-Archive $package "$browser.new" -Force
    Move-Item (Join-Path "$browser.new" 'chrome-headless-shell-win64') $browser
    Remove-Item "$browser.new" -Recurse -Force
    Remove-Item $package
}

# 4. The app itself. Each part is prepared again only when its files changed.
$backend = Join-Path $root 'backend'
$frontend = Join-Path $root 'frontend'
$env:UV_PROJECT_ENVIRONMENT = Join-Path $local 'venv'
$env:UV_CACHE_DIR = Join-Path $local 'uv-cache'
$env:UV_PYTHON_DOWNLOADS = 'never'
$python = Join-Path $local 'venv\Scripts\python.exe'
$pythonHash = $lockHash + (Get-FileHash (Join-Path $backend 'uv.lock')).Hash
if (-not (Test-Stamp 'python' $pythonHash)) {
    Write-Host 'Preparing the server...'
    Invoke-Tool 'Preparing the server' 'uv' @('sync', '--quiet', '--locked', '--no-dev', '--project', $backend, '--python', (Join-Path $tools 'python.exe'))
    Set-Stamp 'python' $pythonHash
}
$webHash = $lockHash + $env:API_INTERNAL_URL + (Get-FolderHash $frontend @('node_modules', '.next', 'next-env.d.ts', 'tsconfig.tsbuildinfo'))
$web = Join-Path $frontend '.next/standalone'
if (-not (Test-Stamp 'web' $webHash)) {
    Write-Host 'Building the web pages (a few minutes)...'
    Push-Location $frontend
    Invoke-Tool 'Downloading web packages' 'npm' @('ci', '--no-audit', '--no-fund', '--loglevel=error')
    Invoke-Tool 'Building the web pages' 'npm' @('run', 'build')
    Pop-Location
    Copy-Item (Join-Path $frontend '.next/static') (Join-Path $web '.next/static') -Recurse
    Set-Stamp 'web' $webHash
}
$renderer = Join-Path $root 'renderer'
$rendererHash = $lockHash + (Get-FolderHash $renderer @('node_modules', 'dist'))
if (-not (Test-Stamp 'renderer' $rendererHash)) {
    Write-Host 'Preparing the video maker...'
    Push-Location $renderer
    Invoke-Tool 'Downloading video packages' 'npm' @('ci', '--omit=dev', '--no-audit', '--no-fund', '--loglevel=error')
    Invoke-Tool 'Preparing the video templates' 'npm' @('run', 'build')
    Pop-Location
    Set-Stamp 'renderer' $rendererHash
}

# 5. Database
if (-not (Test-Path $pgData)) {
    $new = "$pgData.new"
    if (Test-Path $new) { Remove-Item $new -Recurse -Force }
    $secret = Join-Path $local 'pw.tmp'
    [System.IO.File]::WriteAllText($secret, $env:DB_ADMIN_PASSWORD)
    try {
        Invoke-Tool 'Creating the database' 'initdb' @('-D', $new, '-U', 'teamlink_admin', "--pwfile=$secret", '-A', 'scram-sha-256', '-E', 'UTF8', '--locale-provider=builtin', '--builtin-locale=C.UTF-8', '--locale=C')
    } finally { Remove-Item $secret }
    [System.IO.File]::AppendAllText((Join-Path $new 'postgresql.conf'), "`nlisten_addresses = '127.0.0.1'`nport = $($ports.database)`n")
    Move-Item $new $pgData
}

Write-Host 'Starting...'
$pg = @('-h', '127.0.0.1', '-p', "$($ports.database)", '-U', 'teamlink_admin')
Start-Part 'database' 'pg_ctl' @('start', '-D', $pgData, '-l', (Join-Path $logs 'database.log'), '-w') $local { & pg_isready @pg -q; $LASTEXITCODE -eq 0 }
$env:PGPASSWORD = $env:DB_ADMIN_PASSWORD
$exists = & psql @pg -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname = 'teamlink'"
if ($exists -ne '1') { Invoke-Tool 'Creating the database' 'createdb' ($pg + 'teamlink') }
Push-Location $backend
Invoke-Tool 'Preparing the database' $python @('-m', 'app.setup_db')
Pop-Location
# Only the setup step may know these. The publisher's password is given to the publisher alone.
$publisherPassword = $env:DB_PUBLISHER_PASSWORD
Remove-Item Env:PGPASSWORD, Env:DB_ADMIN_PASSWORD, Env:OWNER_PASSWORD, Env:DB_PUBLISHER_PASSWORD -ErrorAction SilentlyContinue

# 6. Everything else
Start-Part 'redis' 'dotnet' @((Join-Path $garnet 'GarnetServer.dll'), '--bind', '127.0.0.1', '--port', "$($ports.redis)", '--memory', '64m', '--page', '1m', '--index', '1m') $local { Test-Port $ports.redis }
Start-Part 'temporal' 'temporal' @('server', 'start-dev', '--ip', '127.0.0.1', '--port', "$($ports.temporal)", '--ui-port', "$($ports.workflows)", '--log-level', 'warn', '--db-filename', (Join-Path $local 'temporal.db')) $local { (Test-Port $ports.temporal) -and (Test-Port $ports.workflows) }
Start-Part 'api' $python @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', "$($ports.api)", '--loop', 'asyncio:SelectorEventLoop') $backend { Test-Url "http://127.0.0.1:$($ports.api)/health/ready" }
$env:RENDERER_PORT = $ports.renderer
$env:RENDERER_BROWSER = Join-Path $browser $(if ($env:OS -eq 'Windows_NT') { 'chrome-headless-shell.exe' } else { 'chrome-headless-shell' })
Invoke-WithoutSecrets { Start-Part 'renderer' 'node' @((Join-Path $renderer 'server.mjs')) $renderer { Test-Url "http://127.0.0.1:$($ports.renderer)/health" } }
Start-Part 'worker' $python @('-m', 'app.worker') $backend { Select-String -Quiet -Path (Join-Path $logs 'worker.err.log') -Pattern 'worker started' }
$env:DB_PUBLISHER_PASSWORD = $publisherPassword
Start-Part 'publisher' $python @('-m', 'app.publisher') $backend { Select-String -Quiet -Path (Join-Path $logs 'publisher.err.log') -Pattern 'publisher started' }
Remove-Item Env:DB_PUBLISHER_PASSWORD
$env:PORT = $ports.web
$env:HOSTNAME = '127.0.0.1'
$env:NODE_ENV = 'production'
Invoke-WithoutSecrets { Start-Part 'web' 'node' @((Join-Path $web 'server.js')) $web { Test-Url "http://127.0.0.1:$($ports.web)/login" } }

Write-Host ''
Write-Host 'Ready: http://localhost:3100' -ForegroundColor Green
if ($password) {
    Write-Host "Email:    $OwnerEmail"
    Write-Host "Password: $password"
    Write-Host 'Sign in, then change this password with "Change password" at the top.'
}
if (-not $env:TL_NO_BROWSER) { Start-Process 'http://localhost:3100' }

# H3Blog - start blog (5000) + admin (5001) in two windows
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    Write-Error "venv not found. Run: uv sync"
}

function Stop-PortListener {
    param([int]$Port)
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($conn) {
        Write-Host "Free port $Port (PID=$($conn.OwningProcess)) ..."
        Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
        Start-Sleep -Milliseconds 500
    }
}

Stop-PortListener -Port 5000
Stop-PortListener -Port 5001

function Start-H3Blog {
    param(
        [string]$Title,
        [string]$FlaskApp,
        [string]$AppMode,
        [int]$Port
    )
    $cmd = @"
`$Host.UI.RawUI.WindowTitle = '$Title'
Set-Location '$Root'
`$env:FLASK_APP = '$FlaskApp'
`$env:H3BLOG_APP_MODE = '$AppMode'
`$env:FLASK_ENV = 'development'
Write-Host '>>> $Title'
Write-Host '>>> http://127.0.0.1:$Port'
Write-Host ''
& '$Python' -m flask run --host=127.0.0.1 --port=$Port
"@
    Start-Process powershell -ArgumentList "-NoExit", "-Command", $cmd | Out-Null
}

Write-Host ""
Write-Host "Starting blog + admin ..."
Write-Host ""

Start-H3Blog -Title "H3Blog blog :5000" -FlaskApp "wsgi_blog:app" -AppMode "blog" -Port 5000
Start-Sleep -Milliseconds 300
Start-H3Blog -Title "H3Blog admin :5001" -FlaskApp "wsgi_admin:app" -AppMode "admin" -Port 5001

Write-Host "Two windows opened:"
Write-Host "  Blog   -> http://127.0.0.1:5000"
Write-Host "  Admin  -> http://127.0.0.1:5001/admin  (admin / 123456)"
Write-Host ""
Write-Host "Close a window to stop that service, or run: .\stop.ps1"
Write-Host ""

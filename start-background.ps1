# 佳伟笔记 - 后台启动（关闭 Cursor 后服务仍继续运行）
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$LogDir = Join-Path $Root "logs"
$PidFile = Join-Path $LogDir "flask.pid"
$OutLog = Join-Path $LogDir "flask-stdout.log"
$ErrLog = Join-Path $LogDir "flask-stderr.log"

if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir | Out-Null
}

# 若已在运行则提示
if (Test-Path $PidFile) {
    $oldPid = Get-Content $PidFile -ErrorAction SilentlyContinue
    if ($oldPid -and (Get-Process -Id $oldPid -ErrorAction SilentlyContinue)) {
        Write-Host "服务已在后台运行 (PID=$oldPid) -> http://127.0.0.1:5000"
        Write-Host "停止服务请执行: .\stop.ps1"
        exit 0
    }
}

# 若 5000 端口已被占用，先结束旧进程
$conn = Get-NetTCPConnection -LocalPort 5000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($conn) {
    Write-Host "停止旧服务 PID=$($conn.OwningProcess) ..."
    Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 1
}

$env:FLASK_APP = "wsgi:app"
$env:FLASK_ENV = "development"

$python = Join-Path $Root ".venv\Scripts\python.exe"
$script = Join-Path $Root "run_dev.py"

$proc = Start-Process `
    -FilePath $python `
    -ArgumentList $script `
    -WorkingDirectory $Root `
    -WindowStyle Hidden `
    -RedirectStandardOutput $OutLog `
    -RedirectStandardError $ErrLog `
    -PassThru

$proc.Id | Set-Content $PidFile

Write-Host "已在后台启动 (PID=$($proc.Id))"
Write-Host "博客首页 -> http://127.0.0.1:5000"
Write-Host "后台管理 -> http://127.0.0.1:5000/admin"
Write-Host "日志文件 -> $OutLog"
Write-Host "停止服务 -> .\stop.ps1"

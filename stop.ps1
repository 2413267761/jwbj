# 佳伟笔记 - 停止后台服务
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $Root "logs\flask.pid"

$stopped = $false

if (Test-Path $PidFile) {
    $flaskPid = [int](Get-Content $PidFile)
    if (Get-Process -Id $flaskPid -ErrorAction SilentlyContinue) {
        Stop-Process -Id $flaskPid -Force
        Write-Host "已停止服务 PID=$flaskPid"
        $stopped = $true
    }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
}

$conn = Get-NetTCPConnection -LocalPort 5000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($conn) {
    Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
    Write-Host "已停止占用 5000 端口的进程 PID=$($conn.OwningProcess)"
    $stopped = $true
}

$conn = Get-NetTCPConnection -LocalPort 5001 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($conn) {
    Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
    Write-Host "已停止占用 5001 端口的进程 PID=$($conn.OwningProcess)"
    $stopped = $true
}

if (-not $stopped) {
    Write-Host "未发现正在运行的服务"
}

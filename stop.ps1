# 佳伟笔记 - 停止博客(5000) + 管理(5001)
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

foreach ($Port in @(5000, 5001)) {
    $conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    foreach ($conn in $conns) {
        $procId = $conn.OwningProcess
        if ($procId -and (Get-Process -Id $procId -ErrorAction SilentlyContinue)) {
            Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
            Write-Host "已停止占用 ${Port} 端口的进程 PID=$procId"
            $stopped = $true
        }
    }
}

if (-not $stopped) {
    Write-Host "未发现正在运行的服务"
}

# 佳伟笔记 - 本地启动脚本
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

# 若 5000 端口已被占用，先结束旧进程
$conn = Get-NetTCPConnection -LocalPort 5000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($conn) {
    Write-Host "停止旧服务 PID=$($conn.OwningProcess) ..."
    Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 1
}

$env:FLASK_APP = "wsgi:app"
$env:FLASK_ENV = "development"

Write-Host "启动佳伟笔记 -> http://127.0.0.1:5000"
Write-Host "后台管理 -> http://127.0.0.1:5000/admin"
Write-Host "健康检查 -> http://127.0.0.1:5000/health"
Write-Host "按 Ctrl+C 停止服务`n"

& ".\.venv\Scripts\python.exe" -c "from wsgi import app; app.run(host='127.0.0.1', port=5000, use_reloader=False)"

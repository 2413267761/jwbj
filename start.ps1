# 佳伟笔记 - 一键启动（博客 5000 + 管理 5001）
# 兼容旧用法：双击 start.ps1 等同于 run.ps1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host ""
Write-Host ">>> 使用双端模式启动（推荐）"
Write-Host "    博客前台  http://127.0.0.1:5000"
Write-Host "    后台管理  http://127.0.0.1:5001/admin"
Write-Host ""

& powershell -ExecutionPolicy Bypass -File (Join-Path $Root "run.ps1")

# 佳伟笔记 - 重启后台服务
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

& (Join-Path $Root "stop.ps1")
Start-Sleep -Seconds 1
& (Join-Path $Root "start-background.ps1")

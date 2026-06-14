#!/bin/bash
# H3Blog 服务器一键部署（需已安装 Docker + Docker Compose）
set -e

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "==> H3Blog 一键部署"
echo "    项目目录: $ROOT"

if ! command -v docker >/dev/null 2>&1; then
    echo "错误: 未检测到 Docker，请先安装: https://docs.docker.com/engine/install/"
    exit 1
fi

if ! docker compose version >/dev/null 2>&1; then
    echo "错误: 未检测到 docker compose 插件"
    exit 1
fi

if [ ! -f .env ]; then
    if [ -f .env.docker.example ]; then
        cp .env.docker.example .env
        echo "==> 已从 .env.docker.example 生成 .env，请编辑 SECRET_KEY 和数据库密码后重新运行"
        echo "    nano .env"
        exit 0
    else
        echo "错误: 缺少 .env 文件"
        exit 1
    fi
fi

mkdir -p uploads logs data

echo "==> 构建并启动容器..."
docker compose up -d --build

echo ""
echo "==> 部署完成"
echo "    前台: http://$(hostname -I 2>/dev/null | awk '{print $1}' || echo '服务器IP'):${HTTP_PORT:-80}/"
echo "    后台: http://.../admin  默认账号 admin / 123456 （请立即修改）"
echo ""
echo "常用命令:"
echo "    查看日志: docker compose logs -f web"
echo "    停止服务: docker compose down"
echo "    重启服务: docker compose restart web"

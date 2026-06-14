# 一键 Docker 部署

## 我能帮你远程部署吗？

AI **不能独立登录你的服务器**，只能在你本机已配置 SSH 时，通过你的电脑执行命令。

若你提供 **服务器 IP、SSH 用户名**（且本机已配好密钥或密码登录），可切换到 Agent 模式让助手尝试远程执行下面步骤。

---

## 方式一：服务器上一键命令（推荐）

**前提**：服务器已安装 [Docker](https://docs.docker.com/engine/install/) 和 Docker Compose 插件。

```bash
# 1. 上传代码到服务器（或用 git clone）
cd /opt
git clone <你的仓库地址> h3blog
cd h3blog

# 2. 生成配置（首次会提示你改 .env）
bash deploy/install.sh

# 3. 编辑 .env：至少修改 SECRET_KEY、数据库密码、H3BLOG_DOMAIN
nano .env

# 4. 再次执行一键部署
bash deploy/install.sh
```

完成后访问：

- 前台：`http://服务器IP/`
- 后台：`http://服务器IP/admin`（默认 `admin` / `123456`，**请立即改密码**）

### 常用运维

```bash
docker compose logs -f web      # 看应用日志
docker compose restart web    # 重启应用
docker compose down             # 停止全部
docker compose up -d --build  # 更新代码后重新构建
```

---

## 方式二：手动 docker compose

```bash
cp .env.docker.example .env
# 编辑 .env
docker compose up -d --build
```

---

## 包含的服务

| 容器 | 说明 |
|------|------|
| `web` | Flask + Gunicorn（8000） |
| `nginx` | 反向代理，对外 80 端口 |
| `mysql` | MySQL 8 数据库 |
| `redis` | 缓存 |

数据持久化在 Docker volumes：`mysql_data`、`uploads_data` 等。

---

## 从本机推送到服务器（示例）

```bash
# Windows PowerShell，需已配置 ssh 密钥
scp -r C:\Users\24132\Desktop\h3blog user@你的IP:/opt/h3blog
ssh user@你的IP "cd /opt/h3blog && bash deploy/install.sh"
```

---

## 生产环境注意

1. 修改 `.env` 中 `SECRET_KEY`、`MYSQL_ROOT_PASSWORD`、`MYSQL_PASSWORD`
2. 修改默认管理员密码
3. 配置域名解析后，可在前面再加 HTTPS（Certbot 或云厂商证书）
4. `.env` 不要提交到 Git

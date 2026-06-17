# H3Blog

基于 Flask 的轻量级博客系统，支持多主题、多数据库、付费阅读与完整后台管理。本项目采用**博客端与管理端分离**架构，便于独立部署与开发调试。

官网参考：[h3blog.com](https://www.h3blog.com)

## 特性概览

### 博客前台
- 多主题切换（`tend`、`pudu` 等），主题模板与静态资源独立
- Markdown 文章、栏目/标签、友链、横幅
- 会员注册登录（`member` 表），VIP 与付费阅读
- 文章投稿与审核、阅读历史、收藏、站内通知
- 生活分享、短视频（轻松时刻）、真理区（辩论）
- QQ 风格社交栏：好友、私聊、群聊、在线状态
- 支付宝 / 微信支付集成
- SEO 友好、sitemap、百度主动推送

### 管理后台
- 基于 RuoYi 风格的后台 UI
- CMS：文章、栏目、标签、素材、评论、投稿审核等
- 系统管理：用户、角色、菜单、字典、机构、日志
- 代码生成器：从模型快速生成 CRUD / API
- AI 辅助：DeepSeek、火山引擎文生图等（可选配置）
- 「预览网站」跳转博客前台

### 架构亮点
- **双端分离**：博客（5000）与后台（5001）独立进程，Session 互不干扰
- **双用户表**：前台 `member`、后台 `user`，权限与登录隔离
- **工厂模式**：`create_app(app_mode='blog'|'admin'|'full')`
- **扩展同步**：启动时自动同步扩展表结构、菜单与会员数据

## 技术栈

| 类别 | 技术 |
|------|------|
| 语言 | Python 3.10+ |
| Web | Flask 3、Flask-Login、Flask-WTF、Flask-SQLAlchemy |
| 数据库 | MySQL（推荐）、SQLite |
| 缓存 | Redis / SimpleCache（可配置） |
| 前端 | Bootstrap、Jinja2、jQuery |
| 包管理 | [uv](https://github.com/astral-sh/uv) |

## 环境要求

- Python 3.10+
- MySQL 8+（推荐）或 SQLite
- Redis（可选，用于缓存）
- Windows / Linux / macOS

## 快速开始

### 1. 克隆项目

```bash
git clone https://gitee.com/pojoin/h3blog.git
cd h3blog
```

### 2. 安装依赖

```bash
# 安装 uv（若尚未安装）
# Windows PowerShell:
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# 同步依赖并创建虚拟环境
uv sync

# 激活虚拟环境
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate
```

### 3. 配置环境变量

在项目根目录创建 `.env` 文件：

```env
FLASK_CONFIG=development
FLASK_APP=wsgi_blog:app

# 数据库（推荐 MySQL）
DATABASE_URL=mysql+pymysql://root:your_password@127.0.0.1:3306/h3blog?charset=utf8mb4

# 站点信息
H3BLOG_TITLE=佳伟笔记
H3BLOG_DOMAIN=127.0.0.1
H3BLOG_TEMPLATE=tend
H3BLOG_UPLOAD_TYPE=local

# 双端分离时，管理端「预览网站」跳转地址
H3BLOG_BLOG_URL=http://127.0.0.1:5000

# 可选：Redis 缓存
# CACHE_TYPE=RedisCache
# CACHE_REDIS_URL=redis://127.0.0.1:6379/0

# 可选：功能开关
H3BLOG_COMMENT=true
H3BLOG_ARTICLE_SUBMIT=true
H3BLOG_LIFE_SHARE=true
H3BLOG_SHORT_VIDEO=true
H3BLOG_DEBATE=true
```

### 4. 初始化数据库

```bash
# 创建数据库（MySQL）
# CREATE DATABASE h3blog CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# 初始化表结构与种子数据
$env:FLASK_APP="wsgi_blog:app"   # Windows PowerShell
flask initdb

# 同步扩展表、字段与菜单（升级项目时建议执行）
flask sync-features

# 将后台会员迁移到 member 表，并同步博客端 admin 账号
flask migrate-members
flask ensure-blog-admin
```

### 5. 启动服务

#### 方式一：一键双端启动（推荐，Windows）

```powershell
.\run.ps1
# 或 .\start.ps1、双击 run.bat（效果相同）
```

将自动打开两个窗口（内部使用 `python -m flask run`）：
- 博客端：http://127.0.0.1:5000
- 管理端：http://127.0.0.1:5001/admin

停止服务：

```powershell
.\stop.ps1
```

#### 方式二：分别启动

```bash
# 博客端（5000）
run_blog.bat        # Windows
# 或
$env:FLASK_APP="wsgi_blog:app"
$env:H3BLOG_APP_MODE="blog"
flask run --host=127.0.0.1 --port=5000

# 管理端（5001）
run_admin.bat       # Windows
# 或
$env:FLASK_APP="wsgi_admin:app"
$env:H3BLOG_APP_MODE="admin"
flask run --host=127.0.0.1 --port=5001
```

#### 方式三：单进程全功能（开发兼容模式）

```bash
$env:FLASK_APP="wsgi:app"
$env:H3BLOG_APP_MODE="full"
flask run
```

博客与后台同端口运行（默认 5000），适合旧版开发习惯。

### 6. 默认账号

| 端 | 地址 | 账号 | 密码 | 说明 |
|----|------|------|------|------|
| 管理后台 | http://127.0.0.1:5001/admin | `admin` | `123456` | `user` 表，管理员 |
| 博客前台 | http://127.0.0.1:5000/login | `admin` | `123456` | `member` 表，需执行 `flask ensure-blog-admin` |

> 上线后请立即修改默认密码。

## 项目结构

```
h3blog/
├── app/
│   ├── admin/          # 管理后台蓝图、视图、模板、静态资源
│   ├── api/            # REST API
│   ├── main/           # 博客前台蓝图与主题 themes/
│   ├── model/          # SQLAlchemy 模型
│   ├── util/           # 工具（支付、权限、迁移、同步等）
│   ├── ext/            # Flask 扩展初始化
│   ├── settings.py     # 配置类
│   └── __init__.py     # 应用工厂 create_app()
├── uploads/            # 本地上传目录
├── logs/               # 日志
├── wsgi_blog.py        # 博客端入口
├── wsgi_admin.py       # 管理端入口
├── wsgi.py             # 全功能入口
├── gunicorn.py         # 生产部署配置
├── run.ps1 / start.ps1 / run.bat / run_blog.bat / run_admin.bat / stop.ps1
├── tests/                # 单元测试
├── .github/workflows/    # CI（GitHub Actions）
└── pyproject.toml      # 依赖定义（uv）
```

## 运行模式说明

| 模式 | 环境变量 | 入口 | 说明 |
|------|----------|------|------|
| `blog` | `H3BLOG_APP_MODE=blog` | `wsgi_blog:app` | 仅博客前台 + API，Session：`h3blog_session` |
| `admin` | `H3BLOG_APP_MODE=admin` | `wsgi_admin:app` | 仅管理后台，Session：`h3admin_session` |
| `full` | `H3BLOG_APP_MODE=full` | `wsgi:app` | 博客 + 后台同进程（兼容旧版） |

## 常用命令

```bash
flask initdb              # 初始化数据库
flask initdb --drop       # 删表重建（危险操作）
flask sync-features       # 同步扩展表结构与菜单
flask migrate-members     # 会员表迁移
flask ensure-blog-admin   # 同步博客端 admin 账号
flask publish-scheduled   # 发布定时文章
flask baidu-push          # 百度链接推送
```

## 测试

```bash
# 本地运行全部单元测试
uv run python -m unittest discover -s tests -p "test_*.py" -v
```

推送至 GitHub 后，`.github/workflows/test.yml` 会在 PR / main 分支上自动执行相同测试。

## 主题开发

前台主题位于 `app/main/themes/{theme_name}/`，包含：

- `base.html`、`index.html`、`article.html` 等 Jinja2 模板
- `static/` 主题专属 CSS / JS / 图片
- `macros/`、`common/` 可复用组件

切换主题：`.env` 中设置 `H3BLOG_TEMPLATE=tend`，或在后台「主题管理」中启用。

详细说明见项目内 `模板开发参考文档.md`、`CLAUDE.md`。

## 生产部署

使用 Gunicorn（需配合 Nginx 反向代理）：

```bash
gunicorn -c gunicorn.py wsgi:app
```

双端分离部署时，建议分别为博客端和管理端配置独立的 Gunicorn 服务与 Nginx `location`。

## 配置参考

更多环境变量见 `app/settings.py` 与 `.env` 示例，主要包括：

- `H3BLOG_BLOG_URL` — 管理端预览博客的地址
- `H3BLOG_UPLOAD_TYPE` — `local` / `qiniu` / `aliyun-oss`
- `H3BLOG_DEEPSEEK_*` — AI 对话
- `VOLC_*` — 火山引擎文生图
- `ALIPAY_*` / `WECHAT_*` — 支付

## 界面预览

![博客首页](uploads/demo/blog/index.png)

![文章编辑](uploads/demo/blog/edit.png)

![代码生成器](uploads/demo/blog/gencode.png)

更多截图见 `uploads/demo/blog/`。

## 参考与致谢

- [RuoYi](https://gitee.com/y_project/RuoYi) — 后台权限管理 UI 参考
- [izone](https://github.com/Hopetree/izone) — Django 博客项目参考

## 许可证

本项目采用 [MIT License](LICENSE)。

## 问题反馈

- Gitee Issues：https://gitee.com/pojoin/h3blog/issues

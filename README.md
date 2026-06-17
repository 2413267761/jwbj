<p align="center">
  <img src="uploads/demo/blog/index.png" alt="H3Blog 博客首页" width="720">
</p>

<h1 align="center">H3Blog</h1>

<p align="center">
  基于 Flask 的轻量级博客 / CMS 系统 · 双端分离 · 多主题 · 社区化扩展
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Flask-3.x-000000?style=flat-square&logo=flask&logoColor=white" alt="Flask">
  <img src="https://img.shields.io/badge/MySQL-8+-4479A1?style=flat-square&logo=mysql&logoColor=white" alt="MySQL">
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="License">
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> ·
  <a href="#功能特性">功能特性</a> ·
  <a href="#架构设计">架构设计</a> ·
  <a href="#界面预览">界面预览</a> ·
  <a href="#文档">文档</a>
</p>

---

## 项目简介

**H3Blog** 是一套面向个人站长与小团队的 **Python 博客系统**。在经典文章、栏目、标签、评论能力之上，内置会员/VIP、付费阅读、投稿审核、真理区辩论、生活分享、短视频、AI 助手、社交聊天等模块，并提供 RuoYi 风格的后台管理与 **代码生成器**，适合二次开发与快速建站。

> 参考站点：[h3blog.com](https://www.h3blog.com)

### 为什么选择 H3Blog？

| 亮点 | 说明 |
|------|------|
| **双端分离** | 博客（5000）与管理端（5001）独立进程，Session 互不干扰，可按需分别部署 |
| **双用户体系** | 前台 `member` 表 + 后台 `user` 表，权限与登录完全隔离 |
| **主题热切换** | 多主题目录独立，支持后台扫描、激活，ZIP 包一键安装 |
| **开箱即用** | 一键启动脚本、扩展表自动同步、种子数据初始化 |
| **可扩展** | 工厂模式 + 蓝图 + 代码生成器，从模型快速生成 CRUD / API |

---

## 功能特性

### 博客前台

- **内容**：Markdown / 富文本文章、栏目树、标签、系列文章、学习路径、RSS
- **会员**：注册登录、VIP、付费阅读、积分、邀请返利、优惠券兑换
- **社区**：文章评论、真理区辩论（赞同投票）、生活分享、轻松时刻（短视频 + 弹幕）
- **社交**：QQ 风格侧边栏 — 好友、私聊、群聊、在线状态、站内通知（含邮件提醒）
- **阅读体验**：暗色模式、阅读进度、继续阅读、相关推荐、文章 TOC、PWA 支持
- **国际化**：中 / 英切换（JSON 词典，无需 Flask-Babel）
- **AI**：DeepSeek 对话、火山引擎文生图/视频（可选配置）
- **SEO**：Sitemap、百度主动推送、自定义 robots.txt

### 管理后台

- **CMS**：文章、栏目、标签、评论、横幅、素材、主题、投稿/生活/辩论/短视频审核
- **系统**：用户、角色、菜单、字典、机构、操作日志、扩展工具（备份、优惠券、审计）
- **代码生成器**：从 SQLAlchemy 模型生成 CRUD / 树形 / API 全套代码
- **AI 辅助**：标题优化、摘要生成等（DeepSeek）
- **运维 CLI**：定时发布、百度推送、VIP 续费提醒、扩展 schema 同步

### 支付与存储

- 支付宝 / 微信支付
- 专题打包付费、文章单篇付费
- 本地 / 七牛 / 阿里云 OSS 上传
- 图片 WebP 自动优化（可选）
- Meilisearch 全文搜索（可选，未配置时回退 SQL）

---

## 架构设计

```mermaid
flowchart TB
    subgraph clients [访问端]
        Browser[浏览器 / PWA]
        APIClient[API 客户端]
    end

    subgraph apps [双进程部署]
        Blog["博客端 :5000<br/>wsgi_blog · member 表"]
        Admin["管理端 :5001<br/>wsgi_admin · user 表"]
    end

    subgraph blueprints [蓝图]
        Main[main 前台]
        AdminBP[admin 后台]
        ApiBP[api 接口]
    end

    subgraph data [数据层]
        MySQL[(MySQL / SQLite)]
        Redis[(Redis 缓存)]
        Meili[(Meilisearch 可选)]
    end

    Browser --> Blog
    Browser --> Admin
    APIClient --> Blog
    Blog --> Main
    Blog --> ApiBP
    Admin --> AdminBP
    Main --> MySQL
    AdminBP --> MySQL
    ApiBP --> MySQL
    Main --> Redis
    Main --> Meili
```

### 运行模式

| 模式 | 入口 | 端口 | 说明 |
|------|------|------|------|
| `blog` | `wsgi_blog:app` | 5000 | 博客前台 + API |
| `admin` | `wsgi_admin:app` | 5001 | 管理后台 |
| `full` | `wsgi:app` | 5000 | 单进程全功能（兼容旧版） |

---

## 技术栈

| 类别 | 技术 |
|------|------|
| 语言 | Python 3.10+ |
| Web | Flask 3、Flask-Login、Flask-WTF、Flask-SQLAlchemy |
| 数据库 | MySQL 8+（推荐）、SQLite |
| 缓存 | Redis / SimpleCache |
| 前端 | Bootstrap 4、Jinja2、jQuery、自研 `baidu-pan` 主题 |
| 包管理 | [uv](https://github.com/astral-sh/uv) |
| 生产 | Gunicorn + Nginx |

---

## 快速开始

### 环境要求

- Python 3.10+
- MySQL 8+（推荐）或 SQLite
- Redis（可选）
- Windows / Linux / macOS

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
H3BLOG_BLOG_URL=http://127.0.0.1:5000

# 功能开关（可选）
H3BLOG_COMMENT=true
H3BLOG_ARTICLE_SUBMIT=true
H3BLOG_LIFE_SHARE=true
H3BLOG_SHORT_VIDEO=true
H3BLOG_DEBATE=true
H3BLOG_PWA_ENABLED=true
H3BLOG_WEBP_UPLOAD=true

# Meilisearch 全文搜索（可选）
# MEILISEARCH_URL=http://127.0.0.1:7700
# MEILISEARCH_API_KEY=
```

### 4. 初始化数据库

```bash
# MySQL 先创建库
# CREATE DATABASE h3blog CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

flask initdb
flask sync-features
flask migrate-members
flask ensure-blog-admin
```

### 5. 启动服务

**Windows 一键双端（推荐）：**

```powershell
.\run.ps1
# 或 .\start.ps1、双击 run.bat
```

- 博客前台：http://127.0.0.1:5000  
- 管理后台：http://127.0.0.1:5001/admin  

停止全部：`.\stop.ps1`

**Linux / macOS 分别启动：**

```bash
# 博客端
export FLASK_APP=wsgi_blog:app
export H3BLOG_APP_MODE=blog
flask run --host=127.0.0.1 --port=5000

# 管理端（另开终端）
export FLASK_APP=wsgi_admin:app
export H3BLOG_APP_MODE=admin
flask run --host=127.0.0.1 --port=5001
```

### 6. 默认账号

| 端 | 地址 | 账号 | 密码 |
|----|------|------|------|
| 管理后台 | http://127.0.0.1:5001/admin | `admin` | `123456` |
| 博客前台 | http://127.0.0.1:5000/login | `admin` | `123456` |

> 博客端 admin 需执行 `flask ensure-blog-admin`。**上线后请立即修改默认密码。**

---

## 项目结构

```
h3blog/
├── app/
│   ├── admin/              # 管理后台（RuoYi 风格）
│   ├── api/                # REST API
│   ├── main/               # 博客前台 + themes/ 主题
│   ├── model/              # SQLAlchemy 模型
│   ├── util/               # 支付、权限、通知、搜索等工具
│   ├── ext/                # Flask 扩展
│   └── settings.py         # 配置
├── uploads/                # 本地上传
├── tests/                  # 单元测试
├── wsgi_blog.py            # 博客端入口
├── wsgi_admin.py           # 管理端入口
├── wsgi.py                 # 全功能入口
├── run.ps1 / start.ps1     # 一键启动
├── stop.ps1                # 停止服务
└── pyproject.toml          # uv 依赖
```

---

## 常用命令

```bash
flask initdb              # 初始化数据库与种子数据
flask initdb --drop       # 删表重建（危险）
flask sync-features       # 同步扩展表结构与菜单
flask migrate-members     # 会员表迁移
flask ensure-blog-admin   # 同步博客端 admin 账号
flask publish-scheduled   # 发布定时文章
flask baidu-push          # 百度链接推送
flask vip-renew-remind    # VIP 到期邮件提醒
```

---

## 测试

```bash
uv run python -m unittest discover -s tests -p "test_*.py" -v
```

---

## 生产部署

双端分离（推荐）：

```bash
gunicorn -b 0.0.0.0:5000 wsgi_blog:app
gunicorn -b 0.0.0.0:5001 wsgi_admin:app
```

单进程（兼容）：

```bash
gunicorn -c gunicorn.py wsgi:app
```

建议配合 Nginx 反向代理，并为博客端、管理端配置独立域名或路径。

---

## 界面预览

| 博客首页 | 文章编辑 |
|:---:|:---:|
| ![博客首页](uploads/demo/blog/index.png) | ![文章编辑](uploads/demo/blog/edit.png) |

| 代码生成器 |
|:---:|
| ![代码生成器](uploads/demo/blog/gencode.png) |

更多截图见 `uploads/demo/blog/`。

---

## 文档

| 文档 | 说明 |
|------|------|
| [技术文档.md](技术文档.md) | 架构、模型、权限、部署详解 |
| [模板开发参考文档.md](模板开发参考文档.md) | 前台主题开发指南 |
| [模板快速开发手册.md](模板快速开发手册.md) | 主题快速上手 |
| [CLAUDE.md](CLAUDE.md) | AI 辅助开发说明（目录与约定） |

---

## 参考与致谢

- [RuoYi](https://gitee.com/y_project/RuoYi) — 后台权限管理 UI 参考  
- [izone](https://github.com/Hopetree/izone) — Django 博客项目参考  

---

## 许可证

本项目采用 [MIT License](LICENSE) 开源。

---

## 问题反馈

- **Gitee Issues**：https://gitee.com/pojoin/h3blog/issues  
- **Pull Request**：欢迎提交 Issue 与 PR  

如果这个项目对你有帮助，欢迎 **Star ⭐** 支持一下！

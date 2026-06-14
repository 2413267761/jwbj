"""本地开发服务器入口（供 start.ps1 / start-background.ps1 调用）"""
from wsgi import app

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, use_reloader=False)

@echo off
cd /d "%~dp0"
set FLASK_APP=wsgi_admin:app
set H3BLOG_APP_MODE=admin
set FLASK_ENV=development
".venv\Scripts\python.exe" -m flask run --host=127.0.0.1 --port=5001

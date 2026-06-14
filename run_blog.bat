@echo off
set FLASK_APP=wsgi_blog:app
set H3BLOG_APP_MODE=blog
set FLASK_ENV=development
flask run --host=127.0.0.1 --port=5000

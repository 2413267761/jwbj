FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_APP=wsgi:app \
    FLASK_CONFIG=production

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc default-libmysqlclient-dev pkg-config curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./

RUN pip install --no-cache-dir \
    "alipay-sdk-python>=3.7.826" "bleach>=6.2.0" "bs4>=0.0.2" "dotenv>=0.9.9" \
    "flask>=3.1.2" "flask-caching>=2.3.1" "flask-login>=0.6.3" "flask-migrate>=4.1.0" \
    "flask-sitemap>=0.4.0" "flask-sqlalchemy>=3.1.1" "flask-wtf>=1.2.2" "geoip2>=5.1.0" \
    "html2text>=2025.4.15" "markdown>=3.9" "markdown-checklist>=0.4.4" "openpyxl>=3.1.5" \
    "oss2>=2.19.1" "pillow>=12.0.0" "pygments>=2.19.2" "pymysql>=1.1.2" "redis>=7.0.0" \
    "volcengine>=1.0.0" "wechatpayv3>=2.0.1" "gunicorn" "gevent"

COPY . .

RUN chmod +x docker/entrypoint.sh \
    && mkdir -p uploads logs data

EXPOSE 8000

ENTRYPOINT ["docker/entrypoint.sh"]

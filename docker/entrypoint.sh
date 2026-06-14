#!/bin/sh
set -e

echo "[h3blog] waiting for database..."
python <<'PY'
import os, sys, time
import pymysql

url = os.environ.get("DATABASE_URL", "")
# mysql+pymysql://user:pass@host:port/db?charset=utf8mb4
if "mysql" not in url:
    sys.exit(0)

part = url.split("://", 1)[1]
auth, rest = part.split("@", 1)
user, password = auth.split(":", 1)
host_port, db_part = rest.split("/", 1)
host, port = host_port.split(":", 1)
db = db_part.split("?", 1)[0]

for i in range(60):
    try:
        pymysql.connect(host=host, port=int(port), user=user, password=password, database=db, charset="utf8mb4")
        print("[h3blog] database is ready")
        break
    except Exception as e:
        if i == 59:
            raise
        print(f"[h3blog] database not ready ({e}), retry...")
        time.sleep(2)
PY

export FLASK_APP=wsgi:app
export FLASK_CONFIG="${FLASK_CONFIG:-production}"

INIT_FLAG=/app/data/.db_initialized
if [ ! -f "$INIT_FLAG" ]; then
    echo "[h3blog] initializing database..."
    flask initdb || true
    flask sync-features || true
    touch "$INIT_FLAG"
    echo "[h3blog] database initialized (default admin: admin / 123456)"
else
    flask sync-features || true
fi

echo "[h3blog] starting gunicorn..."
exec gunicorn -c gunicorn_docker.py wsgi:app

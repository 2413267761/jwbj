"""Docker / 容器内 Gunicorn 配置（监听 0.0.0.0:8000）"""
import multiprocessing
from pathlib import Path

project_path = Path(__file__).resolve().parent

bind = "0.0.0.0:8000"
backlog = 512
chdir = str(project_path)
timeout = 120
worker_class = "gevent"
workers = min(multiprocessing.cpu_count() * 2 + 1, 4)
threads = 2
loglevel = "info"
access_log_format = '%(t)s %(p)s %(h)s "%(r)s" %(s)s %(L)s %(b)s %(f)s" "%(a)s"'
capture_output = True
accesslog = "-"
errorlog = "-"

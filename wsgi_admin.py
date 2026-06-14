import os
from dotenv import load_dotenv

dotenv_path = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path, override=True)

os.environ.setdefault('H3BLOG_APP_MODE', 'admin')

from app import create_app

app = create_app(app_mode='admin')

import os
from pathlib import Path

BASE_DIR = Path(__file__).parent

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'change-me-in-production-please')
    # Default to /tmp for local dev (SQLite can't be on a network mount).
    # On Railway/cloud, set DATABASE_URL to a postgres:// URI.
    _default_db = 'sqlite:////tmp/sinclair_tms.db'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', _default_db)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True
    UPLOAD_FOLDER = BASE_DIR / 'uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max upload

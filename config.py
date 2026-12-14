import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    BASE_DIR = BASE_DIR
    SECRET_KEY = os.environ.get('SECRET_KEY', 'optistock-super-secret-key-prod-2026')
    
    # PostgreSQL support with auto-fallback to SQLite for seamless local execution
    db_url = os.environ.get('DATABASE_URL') or os.environ.get('POSTGRESQL_URL')
    if db_url and db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql://", 1)
    
    SQLALCHEMY_DATABASE_URI = db_url or f"sqlite:///{os.path.join(BASE_DIR, 'optistock.db')}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload size
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    
    # ML & Forecasting settings
    DEFAULT_FORECAST_HORIZON_DAYS = 14
    SAFETY_STOCK_PERCENTILE = 0.20  # 20% safety buffer for restock alerts

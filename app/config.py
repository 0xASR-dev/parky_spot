import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or os.urandom(24)
    
    # Database configuration
    # Neon uses postgresql:// but SQLAlchemy needs postgresql+psycopg2://
    database_url = os.environ.get('DATABASE_URL')
    if database_url:
        # Handle Neon's postgres:// or postgresql:// URLs
        if database_url.startswith('postgres://'):
            database_url = database_url.replace('postgres://', 'postgresql+psycopg2://', 1)
        elif database_url.startswith('postgresql://') and '+' not in database_url:
            database_url = database_url.replace('postgresql://', 'postgresql+psycopg2://', 1)
        SQLALCHEMY_DATABASE_URI = database_url
    else:
        SQLALCHEMY_DATABASE_URI = 'sqlite:///parkyspot.db'
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # SSL mode for Neon (required for production)
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
    }

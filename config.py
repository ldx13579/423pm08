import os
from datetime import timedelta

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    basedir = os.path.abspath(os.path.dirname(__file__))
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'rental_platform.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-key'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)
    
    UPLOAD_FOLDER = os.path.join(basedir, 'uploads')
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'webm', 'mov', 'avi'}
    
    CONTRACT_FOLDER = os.path.join(basedir, 'contracts')
    RECEIPT_FOLDER = os.path.join(basedir, 'receipts')
    
    DAILY_LATE_FEE_RATE = float(os.environ.get('DAILY_LATE_FEE_RATE', 0.005))
    LATE_FEE_PERCENTAGE = DAILY_LATE_FEE_RATE
    LATE_FEE_GRACE_DAYS = int(os.environ.get('LATE_FEE_GRACE_DAYS', 3))
    
    MAIL_SERVER = os.environ.get('MAIL_SERVER') or 'smtp.example.com'
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME') or ''
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD') or ''
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER') or 'noreply@rental.com'
    
    SMS_PROVIDER = os.environ.get('SMS_PROVIDER') or 'mock'
    
    ALIYUN_ACCESS_KEY = os.environ.get('ALIYUN_ACCESS_KEY') or ''
    ALIYUN_ACCESS_SECRET = os.environ.get('ALIYUN_ACCESS_SECRET') or ''
    ALIYUN_SMS_SIGN_NAME = os.environ.get('ALIYUN_SMS_SIGN_NAME') or ''
    
    TENCENT_SECRET_ID = os.environ.get('TENCENT_SECRET_ID') or ''
    TENCENT_SECRET_KEY = os.environ.get('TENCENT_SECRET_KEY') or ''
    TENCENT_SMS_APP_ID = os.environ.get('TENCENT_SMS_APP_ID') or ''
    TENCENT_SMS_SIGN_NAME = os.environ.get('TENCENT_SMS_SIGN_NAME') or ''
    
    SMS_API_KEY = os.environ.get('SMS_API_KEY') or ''
    SMS_API_SECRET = os.environ.get('SMS_API_SECRET') or ''
    
    ID_VERIFICATION_API_KEY = os.environ.get('ID_VERIFICATION_API_KEY') or ''
    ESIGN_API_KEY = os.environ.get('ESIGN_API_KEY') or ''
    
    ASYNC_TASK_ENABLED = True
    ASYNC_TASK_AUTO_START_WORKER = True
    ASYNC_TASK_POLL_INTERVAL = int(os.environ.get('ASYNC_TASK_POLL_INTERVAL', 5))
    
    CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL') or 'redis://localhost:6379/0'
    CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND') or 'redis://localhost:6379/0'

class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_ECHO = True

class ProductionConfig(Config):
    DEBUG = False

class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}

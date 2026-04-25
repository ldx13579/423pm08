from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from config import config

db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()
jwt = JWTManager()

def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    
    from app.models import User
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '请先登录'
    
    from app.routes.main import main as main_blueprint
    app.register_blueprint(main_blueprint)
    
    from app.routes.auth import auth as auth_blueprint
    app.register_blueprint(auth_blueprint, url_prefix='/auth')
    
    from app.routes.property import property as property_blueprint
    app.register_blueprint(property_blueprint, url_prefix='/property')
    
    from app.routes.booking import booking as booking_blueprint
    app.register_blueprint(booking_blueprint, url_prefix='/booking')
    
    from app.routes.application import application as application_blueprint
    app.register_blueprint(application_blueprint, url_prefix='/application')
    
    from app.routes.contract import contract as contract_blueprint
    app.register_blueprint(contract_blueprint, url_prefix='/contract')
    
    from app.routes.payment import payment as payment_blueprint
    app.register_blueprint(payment_blueprint, url_prefix='/payment')
    
    from app.routes.landlord_verification import landlord_verification as landlord_verification_blueprint
    app.register_blueprint(landlord_verification_blueprint, url_prefix='/landlord-verification')
    
    from app.routes.comparison import comparison as comparison_blueprint
    app.register_blueprint(comparison_blueprint, url_prefix='/comparison')
    
    from app.routes.tenant_review import tenant_review as tenant_review_blueprint
    app.register_blueprint(tenant_review_blueprint, url_prefix='/tenant-review')
    
    from app.routes.contract_reminder import contract_reminder as contract_reminder_blueprint
    app.register_blueprint(contract_reminder_blueprint, url_prefix='/contract-reminder')
    
    from app.api.v1 import api as api_blueprint
    app.register_blueprint(api_blueprint, url_prefix='/api/v1')
    
    with app.app_context():
        db.create_all()
    
    return app

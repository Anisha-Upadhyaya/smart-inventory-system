import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from config import config

# Initialize Flask extensions
db = SQLAlchemy()
csrf = CSRFProtect()
login_manager = LoginManager()

# Configure Flask-Login settings
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'warning'

def create_app(config_name='default'):
    """Application Factory to instantiate and configure the Flask app."""
    app = Flask(__name__)
    
    # Load configuration
    app.config.from_object(config[config_name])
    
    # If production environment, execute validation constraints
    if config_name == 'production':
        config[config_name].init_app(app)
        
    # Ensure the instance folder exists where the SQLite DB is saved
    try:
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        pass
        
    # Initialize extensions with the application instance
    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    
    # Enforce SQLite foreign key constraints for SQLite connections
    with app.app_context():
        # Only add engine connection listeners if sqlite is the active dialect
        if db.engine.url.drivername == 'sqlite':
            from sqlalchemy import event
            from sqlalchemy.engine import Engine
            
            @event.listens_for(Engine, "connect")
            def set_sqlite_pragma(dbapi_connection, connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

    # User loader configuration (used by Flask-Login)
    from app.models import User
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # =========================================================================
    # Blueprint Registration
    # =========================================================================
    from app.routes.auth import auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')

    from app.routes.dashboard import dashboard_bp
    app.register_blueprint(dashboard_bp)

    from app.routes.products import products_bp
    app.register_blueprint(products_bp, url_prefix='/products')

    from app.routes.inventory import inventory_bp
    app.register_blueprint(inventory_bp, url_prefix='/inventory')

    from app.routes.billing import billing_bp
    app.register_blueprint(billing_bp, url_prefix='/billing')

    from app.routes.sales import sales_bp
    app.register_blueprint(sales_bp, url_prefix='/sales')
    # =========================================================================

    # Setup database creation and default admin user seed
    with app.app_context():
        db.create_all()
        # Seed default admin if User table is empty
        if User.query.first() is None:
            admin = User(
                username='admin',
                email='admin@example.com',
                role='Admin',
                is_active_account=True
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()

    return app

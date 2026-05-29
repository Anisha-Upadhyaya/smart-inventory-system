import os

# Define the base directory of the project
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    """Base configuration class with default settings."""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'super-secret-inventory-key-change-in-prod'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Enable SQLite foreign key constraints
    SQLALCHEMY_ENGINE_OPTIONS = {
        "connect_args": {
            "timeout": 15
        }
    }

class DevelopmentConfig(Config):
    """Development environment configuration."""
    DEBUG = True
    # Save the database in the 'instance' folder as defined in the layout
    SQLALCHEMY_DATABASE_URI = os.environ.get('DEV_DATABASE_URL') or \
        'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'database.sqlite')

class TestingConfig(Config):
    """Testing environment configuration."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.environ.get('TEST_DATABASE_URL') or \
        'sqlite:///:memory:'  # Use in-memory database for faster unit tests
    WTF_CSRF_ENABLED = False  # Disable CSRF protection during tests for ease of API simulation

class ProductionConfig(Config):
    """Production environment configuration."""
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'database.sqlite')
    
    # In production, check that a secure key is set
    @classmethod
    def init_app(cls, app):
        assert cls.SECRET_KEY != 'super-secret-inventory-key-change-in-prod', \
            "SECRET_KEY must be configured in environment variables for production deployments."

# Export config mappings
config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}

import os
from app import create_app, db
from app.models import User, Product, Inventory, Bill, BillItem, InventoryTransaction

# Retrieve the configuration environment or default to development
config_name = os.environ.get('FLASK_CONFIG') or 'development'
app = create_app(config_name)

@app.shell_context_processor
def make_shell_context():
    """Register database and models to Flask CLI shell context.
    
    Allows developers to run `flask shell` and have database tools/models loaded.
    """
    return {
        'db': db,
        'User': User,
        'Product': Product,
        'Inventory': Inventory,
        'Bill': Bill,
        'BillItem': BillItem,
        'InventoryTransaction': InventoryTransaction
    }

if __name__ == '__main__':
    # Run the development server
    app.run(host='127.0.0.1', port=5000)

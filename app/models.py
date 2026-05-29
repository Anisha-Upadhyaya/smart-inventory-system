from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db

class User(UserMixin, db.Model):
    """User model representing authentication accounts."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False, index=True)
    role = db.Column(db.String(20), default='Staff', nullable=False)
    is_active_account = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    bills = db.relationship('Bill', back_populates='user', lazy='dynamic')
    transactions = db.relationship('InventoryTransaction', back_populates='user', lazy='dynamic')

    # Flask-Login override (UserMixin defaults to is_active, but we use custom active states)
    @property
    def is_active(self):
        return self.is_active_account

    def set_password(self, password):
        """Generates a secure password hash."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Validates the input password against the stored hash."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username} (Role: {self.role})>"


class Product(db.Model):
    """Product model containing base descriptions and prices for stock items."""
    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(50), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False, index=True)
    category = db.Column(db.String(50), nullable=False, index=True)
    cost_price = db.Column(db.Numeric(10, 2), nullable=False)
    selling_price = db.Column(db.Numeric(10, 2), nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    # One-to-One with Inventory: uselist=False ensures singular object mapper
    inventory = db.relationship('Inventory', back_populates='product', uselist=False, cascade='all, delete-orphan')
    bill_items = db.relationship('BillItem', back_populates='product', lazy='dynamic')
    transactions = db.relationship('InventoryTransaction', back_populates='product', lazy='dynamic')

    def __repr__(self):
        return f"<Product {self.name} (SKU: {self.sku})>"


class Inventory(db.Model):
    """Inventory model managing live count and reordering flags for Products."""
    __tablename__ = 'inventory'

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), unique=True, nullable=False)
    quantity = db.Column(db.Integer, default=0, nullable=False)
    reorder_level = db.Column(db.Integer, default=10, nullable=False)
    location = db.Column(db.String(100), nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    product = db.relationship('Product', back_populates='inventory')

    # SQLite constraint check logic
    __table_args__ = (
        db.CheckConstraint('quantity >= 0', name='check_positive_quantity'),
    )

    @property
    def is_low_stock(self):
        """Returns True if stock quantity drops to or below the reorder level."""
        return self.quantity <= self.reorder_level

    def __repr__(self):
        return f"<Inventory ProductID: {self.product_id} Qty: {self.quantity}>"


class Bill(db.Model):
    """Bill model representing transactions generated at checkout."""
    __tablename__ = 'bills'

    id = db.Column(db.Integer, primary_key=True)
    invoice_no = db.Column(db.String(50), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    customer_name = db.Column(db.String(100), default='Walk-in', nullable=False)
    customer_phone = db.Column(db.String(20), nullable=True)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)
    tax = db.Column(db.Numeric(10, 2), default=0.00, nullable=False)
    discount = db.Column(db.Numeric(10, 2), default=0.00, nullable=False)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    payment_mode = db.Column(db.String(20), default='Cash', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    user = db.relationship('User', back_populates='bills')
    items = db.relationship('BillItem', back_populates='bill', cascade='all, delete-orphan')

    def __repr__(self):
        return f"<Bill Invoice: {self.invoice_no} Total: {self.total_amount}>"


class BillItem(db.Model):
    """BillItem model representing individual rows in checkout transactions."""
    __tablename__ = 'bill_items'

    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey('bills.id', ondelete='CASCADE'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)

    # Relationships
    bill = db.relationship('Bill', back_populates='items')
    product = db.relationship('Product', back_populates='bill_items')

    __table_args__ = (
        db.CheckConstraint('quantity > 0', name='check_minimum_bill_quantity'),
    )

    def __repr__(self):
        return f"<BillItem BillID: {self.bill_id} ProductID: {self.product_id} Qty: {self.quantity}>"


class InventoryTransaction(db.Model):
    """InventoryTransaction ledger tracking inflows and outflows of stock."""
    __tablename__ = 'inventory_transactions'

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # 'IN', 'OUT', 'ADJUST'
    quantity = db.Column(db.Integer, nullable=False)
    reference_id = db.Column(db.Integer, nullable=True)  # References bills.id if type is 'OUT'
    notes = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    product = db.relationship('Product', back_populates='transactions')
    user = db.relationship('User', back_populates='transactions')

    __table_args__ = (
        db.CheckConstraint("type IN ('IN', 'OUT', 'ADJUST')", name='check_valid_transaction_type'),
    )

    def __repr__(self):
        return f"<InventoryTransaction {self.type} ProductID: {self.product_id} Qty: {self.quantity}>"

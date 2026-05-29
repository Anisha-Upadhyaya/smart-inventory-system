from flask import Blueprint, render_template, jsonify
from flask_login import login_required
from sqlalchemy import func
from app.models import Product, Inventory, Bill, db

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
@dashboard_bp.route('/dashboard')
@login_required
def index():
    """Renders the main dashboard showing real-time stats metrics."""
    # Compute metrics
    total_products = Product.query.count()
    
    total_inventory = db.session.query(func.sum(Inventory.quantity)).scalar() or 0
    
    total_revenue = db.session.query(func.sum(Bill.total_amount)).scalar() or 0
    
    low_stock_count = db.session.query(Inventory).filter(Inventory.quantity <= Inventory.reorder_level).count()
    
    # Retrieve top 5 recent bills
    recent_bills = Bill.query.order_by(Bill.created_at.desc()).limit(5).all()
    
    # Retrieve 5 items currently lowest in stock
    critical_stock = db.session.query(Product, Inventory).join(Inventory, Product.id == Inventory.product_id)\
        .order_by(Inventory.quantity.asc()).limit(5).all()

    return render_template(
        'dashboard/index.html',
        total_products=total_products,
        total_inventory=total_inventory,
        total_revenue=total_revenue,
        low_stock_count=low_stock_count,
        recent_bills=recent_bills,
        critical_stock=critical_stock
    )

@dashboard_bp.route('/api/stats')
@login_required
def stats_api():
    """Returns JSON analytics data for Chart.js dashboard charts."""
    # 1. Monthly Sales Revenue (last 6 months)
    # Using strftime to group by month in SQLite: '%Y-%m'
    monthly_sales = db.session.query(
        func.strftime('%Y-%m', Bill.created_at).label('month'),
        func.sum(Bill.total_amount).label('revenue')
    ).group_by('month').order_by('month').limit(6).all()
    
    months_labels = [row.month for row in monthly_sales]
    revenue_data = [float(row.revenue) for row in monthly_sales]
    
    # 2. Product Category Distribution
    category_data = db.session.query(
        Product.category,
        func.count(Product.id).label('count')
    ).group_by(Product.category).all()
    
    categories = [row.category for row in category_data]
    category_counts = [row.count for row in category_data]
    
    return jsonify({
        'months': months_labels or ['No Data'],
        'revenue': revenue_data or [0],
        'categories': categories or ['No Data'],
        'category_counts': category_counts or [0]
    })

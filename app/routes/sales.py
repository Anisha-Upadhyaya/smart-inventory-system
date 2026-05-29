from flask import Blueprint, render_template, request, get_template_attribute, jsonify
from flask_login import login_required
from app.models import Bill, BillItem, Product, User, db
from datetime import datetime

sales_bp = Blueprint('sales', __name__)

@sales_bp.route('/')
@login_required
def history():
    """Displays filterable table of past bills."""
    search_query = request.args.get('search', '').strip()
    start_date_str = request.args.get('start_date', '').strip()
    end_date_str = request.args.get('end_date', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 15

    query = Bill.query

    # Search filter: matches invoice number, customer name, customer phone, or billing username
    if search_query:
        query = query.join(User).filter(
            (Bill.invoice_no.ilike(f'%{search_query}%')) |
            (Bill.customer_name.ilike(f'%{search_query}%')) |
            (Bill.customer_phone.ilike(f'%{search_query}%')) |
            (User.username.ilike(f'%{search_query}%'))
        )

    # Date range filters
    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
            query = query.filter(Bill.created_at >= start_date)
        except ValueError:
            pass  # Ignore invalid date formats
            
    if end_date_str:
        try:
            # Enforce range matching end of the day (23:59:59)
            end_date = datetime.strptime(f"{end_date_str} 23:59:59", '%Y-%m-%d %H:%M:%S')
            query = query.filter(Bill.created_at <= end_date)
        except ValueError:
            pass

    pagination = query.order_by(Bill.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    bills = pagination.items

    return render_template(
        'sales/history.html',
        bills=bills,
        pagination=pagination,
        search_query=search_query,
        start_date=start_date_str,
        end_date=end_date_str
    )

@sales_bp.route('/<int:id>')
@login_required
def invoice_details(id):
    """Fetches details of a single bill to render in an AJAX invoice detail modal."""
    bill = Bill.query.get_or_404(id)
    # Fetch invoice items with product details
    items = db.session.query(BillItem, Product).join(Product, BillItem.product_id == Product.id)\
        .filter(BillItem.bill_id == bill.id).all()
        
    return render_template(
        'sales/invoice_modal.html',
        bill=bill,
        items=items
    )

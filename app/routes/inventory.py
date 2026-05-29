from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.models import Product, Inventory, InventoryTransaction, db

inventory_bp = Blueprint('inventory', __name__)

@inventory_bp.route('/')
@login_required
def stock_status():
    """Displays live stock quantities, location codes, and low stock warnings."""
    # Fetch all items joining products and inventory tables
    items = db.session.query(Product, Inventory).join(Inventory, Product.id == Inventory.product_id)\
        .order_by(Product.name.asc()).all()
    return render_template('inventory/stock.html', items=items)

@inventory_bp.route('/adjust', methods=['POST'])
@login_required
def adjust_stock():
    """Performs manual stock intakes, reductions, and audits."""
    # Adjusting stock requires Admin role for security audits
    if current_user.role != 'Admin':
        flash('Permission denied. Admin privileges required for manual adjustments.', 'danger')
        return redirect(url_for('inventory.stock_status'))

    product_id = request.form.get('product_id', type=int)
    adj_type = request.form.get('type')  # 'IN', 'OUT', 'ADJUST'
    quantity = request.form.get('quantity', type=int)
    notes = request.form.get('notes', '').strip()

    if not product_id or not adj_type or quantity is None or quantity < 0:
        flash('Invalid input parameters.', 'warning')
        return redirect(url_for('inventory.stock_status'))

    product = Product.query.get_or_404(product_id)
    inventory = product.inventory

    if not inventory:
        flash('Inventory record not found for this product.', 'danger')
        return redirect(url_for('inventory.stock_status'))

    try:
        old_qty = inventory.quantity
        new_qty = old_qty

        # Process adjustment math
        if adj_type == 'IN':
            new_qty = old_qty + quantity
            tx_qty = quantity
        elif adj_type == 'OUT':
            if old_qty < quantity:
                flash(f'Insufficient stock. Current: {old_qty}, Requested reduction: {quantity}', 'danger')
                return redirect(url_for('inventory.stock_status'))
            new_qty = old_qty - quantity
            tx_qty = -quantity
        elif adj_type == 'ADJUST':
            new_qty = quantity
            tx_qty = quantity - old_qty
        else:
            flash('Invalid adjustment type selected.', 'danger')
            return redirect(url_for('inventory.stock_status'))

        # DB updates in single transaction
        inventory.quantity = new_qty
        
        tx_log = InventoryTransaction(
            product_id=product.id,
            user_id=current_user.id,
            type=adj_type,
            quantity=tx_qty,
            notes=notes or f"Manual adjustment: {adj_type} from {old_qty} to {new_qty}."
        )
        db.session.add(tx_log)
        db.session.commit()

        flash(f'Stock adjusted successfully for product: "{product.name}".', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adjusting stock: {str(e)}', 'danger')

    return redirect(url_for('inventory.stock_status'))

@inventory_bp.route('/logs')
@login_required
def view_logs():
    """Displays chronological auditing ledger for all inventory adjustments."""
    page = request.args.get('page', 1, type=int)
    per_page = 15
    
    pagination = db.session.query(InventoryTransaction, Product)\
        .join(Product, InventoryTransaction.product_id == Product.id)\
        .order_by(InventoryTransaction.created_at.desc())\
        .paginate(page=page, per_page=per_page, error_out=False)
        
    logs = pagination.items

    return render_template(
        'inventory/logs.html',
        logs=logs,
        pagination=pagination
    )

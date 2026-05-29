from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from app.models import Product, Inventory, Bill, BillItem, InventoryTransaction, db
from decimal import Decimal
from datetime import datetime

billing_bp = Blueprint('billing', __name__)

@billing_bp.route('/')
@login_required
def pos():
    """Renders the Point-of-Sale checkout terminal."""
    return render_template('billing/pos.html')

@billing_bp.route('/search-products')
@login_required
def search_products():
    """Live search endpoint returning matching product details in JSON format."""
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify([])

    # Match by Name, SKU or Category
    results = db.session.query(Product, Inventory).join(Inventory, Product.id == Inventory.product_id)\
        .filter(
            (Product.name.ilike(f'%{query}%')) | 
            (Product.sku.ilike(f'%{query}%'))
        ).limit(10).all()

    output = []
    for product, inv in results:
        output.append({
            'id': product.id,
            'name': product.name,
            'sku': product.sku,
            'selling_price': float(product.selling_price),
            'stock': inv.quantity
        })
    
    return jsonify(output)

@billing_bp.route('/checkout', methods=['POST'])
@login_required
def checkout():
    """Atomic transaction processing for checkout invoice submission."""
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'No transaction payload received.'}), 400

    items_data = data.get('items', [])
    if not items_data:
        return jsonify({'success': False, 'message': 'Shopping cart is empty.'}), 400

    customer_name = data.get('customer_name', '').strip() or 'Walk-in'
    customer_phone = data.get('customer_phone', '').strip() or None
    payment_mode = data.get('payment_mode', 'Cash').strip()
    
    try:
        discount = Decimal(str(data.get('discount', 0)))
        tax = Decimal(str(data.get('tax', 0)))
    except (ValueError, ArithmeticError):
        return jsonify({'success': False, 'message': 'Invalid discount or tax inputs.'}), 400

    # Verification: check quantities & availability first before modifying anything
    errors = []
    checkout_items = []  # list of tuples (product, inventory, requested_qty)
    subtotal = Decimal('0.00')

    for item in items_data:
        p_id = item.get('product_id')
        qty = item.get('quantity')
        
        try:
            qty = int(qty)
            if qty <= 0:
                raise ValueError()
        except (ValueError, TypeError):
            errors.append(f"Invalid quantity '{qty}' for product ID {p_id}.")
            continue

        product = Product.query.get(p_id)
        if not product:
            errors.append(f"Product ID {p_id} not found in catalog.")
            continue
            
        inv = product.inventory
        if not inv:
            errors.append(f"Inventory record missing for item '{product.name}'.")
            continue

        if inv.quantity < qty:
            errors.append(f"Insufficient stock for '{product.name}'. Requested: {qty}, Available: {inv.quantity}.")
            continue

        checkout_items.append((product, inv, qty))
        subtotal += product.selling_price * qty

    if errors:
        return jsonify({'success': False, 'errors': errors}), 400

    # Start atomic transaction
    try:
        # Generate custom Invoice Number: INV-YYYYMMDD-XXXX
        today_str = datetime.utcnow().strftime('%Y%m%d')
        # Use simple count lock on database to determine today's index
        invoice_count = Bill.query.filter(Bill.invoice_no.like(f'INV-{today_str}-%')).count()
        invoice_no = f"INV-{today_str}-{(invoice_count + 1):04d}"

        # Calculate absolute totals
        # discount is flat currency reduction
        # tax is flat percentage of (subtotal - discount)
        net_after_discount = max(Decimal('0.00'), subtotal - discount)
        tax_amount = (net_after_discount * tax / Decimal('100')).quantize(Decimal('0.01'))
        total_amount = (net_after_discount + tax_amount).quantize(Decimal('0.01'))

        # Create Bill Header
        new_bill = Bill(
            invoice_no=invoice_no,
            user_id=current_user.id,
            customer_name=customer_name,
            customer_phone=customer_phone,
            subtotal=subtotal,
            tax=tax_amount,
            discount=discount,
            total_amount=total_amount,
            payment_mode=payment_mode
        )
        db.session.add(new_bill)
        db.session.flush()  # Extract new_bill.id

        # Insert items, adjust stock, and append transaction log entries
        for product, inv, qty in checkout_items:
            # 1. Deduct stock
            inv.quantity -= qty
            
            # 2. Add Bill Item Line
            item_subtotal = product.selling_price * qty
            new_item = BillItem(
                bill_id=new_bill.id,
                product_id=product.id,
                quantity=qty,
                unit_price=product.selling_price,
                subtotal=item_subtotal
            )
            db.session.add(new_item)

            # 3. Write Ledger Log
            tx_log = InventoryTransaction(
                product_id=product.id,
                user_id=current_user.id,
                type='OUT',
                quantity=-qty,
                reference_id=new_bill.id,
                notes=f"Sold {qty} units. Invoice: {invoice_no}."
            )
            db.session.add(tx_log)

        db.session.commit()
        return jsonify({
            'success': True,
            'message': 'Transaction processed successfully.',
            'invoice_no': invoice_no,
            'bill_id': new_bill.id
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Database transaction failed: {str(e)}'}), 500

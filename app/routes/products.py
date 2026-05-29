from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.models import Product, Inventory, db
from decimal import Decimal

products_bp = Blueprint('products', __name__)

@products_bp.route('/')
@login_required
def list_products():
    """Renders lists of products with search and pagination."""
    search_query = request.args.get('search', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 10

    query = Product.query
    if search_query:
        query = query.filter(
            (Product.name.ilike(f'%{search_query}%')) | 
            (Product.sku.ilike(f'%{search_query}%')) |
            (Product.category.ilike(f'%{search_query}%'))
        )
    
    pagination = query.order_by(Product.name.asc()).paginate(page=page, per_page=per_page, error_out=False)
    products = pagination.items

    return render_template(
        'products/list.html',
        products=products,
        pagination=pagination,
        search_query=search_query
    )

@products_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_product():
    """Allows Admin users to register new products."""
    if current_user.role != 'Admin':
        flash('Permission denied. Admin privileges required to add products.', 'danger')
        return redirect(url_for('products.list_products'))

    if request.method == 'POST':
        sku = request.form.get('sku', '').strip().upper()
        name = request.form.get('name', '').strip()
        category = request.form.get('category', '').strip()
        cost_price = request.form.get('cost_price')
        selling_price = request.form.get('selling_price')
        description = request.form.get('description', '').strip()
        
        # Inventory fields to seed the linked record
        reorder_level = request.form.get('reorder_level', 10, type=int)
        location = request.form.get('location', '').strip()

        # Validation
        if not sku or not name or not category or not cost_price or not selling_price:
            flash('Please fill in all required fields.', 'warning')
            return render_template('products/form.html', action='Add', product=None)

        # Check unique SKU
        if Product.query.filter_by(sku=sku).first():
            flash(f'SKU "{sku}" already exists. Please choose a unique SKU.', 'warning')
            return render_template('products/form.html', action='Add', product=None)

        try:
            cost = Decimal(cost_price)
            sell = Decimal(selling_price)
            if cost < 0 or sell < 0:
                raise ValueError("Prices cannot be negative.")
        except (ValueError, ArithmeticError):
            flash('Please enter valid numeric price fields.', 'warning')
            return render_template('products/form.html', action='Add', product=None)

        # Start database operation to ensure atomicity
        try:
            new_product = Product(
                sku=sku,
                name=name,
                category=category,
                cost_price=cost,
                selling_price=sell,
                description=description
            )
            db.session.add(new_product)
            db.session.flush()  # Flush to get the product.id

            # Initialize matching inventory row
            new_inventory = Inventory(
                product_id=new_product.id,
                quantity=0,
                reorder_level=reorder_level,
                location=location or None
            )
            db.session.add(new_inventory)
            db.session.commit()
            
            flash(f'Product "{name}" added successfully.', 'success')
            return redirect(url_for('products.list_products'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding product: {str(e)}', 'danger')
            return render_template('products/form.html', action='Add', product=None)

    return render_template('products/form.html', action='Add', product=None)

@products_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    """Allows Admin users to edit an existing product."""
    if current_user.role != 'Admin':
        flash('Permission denied. Admin privileges required to edit products.', 'danger')
        return redirect(url_for('products.list_products'))

    product = Product.query.get_or_404(id)

    if request.method == 'POST':
        sku = request.form.get('sku', '').strip().upper()
        name = request.form.get('name', '').strip()
        category = request.form.get('category', '').strip()
        cost_price = request.form.get('cost_price')
        selling_price = request.form.get('selling_price')
        description = request.form.get('description', '').strip()
        
        # Inventory fields
        reorder_level = request.form.get('reorder_level', 10, type=int)
        location = request.form.get('location', '').strip()

        # Validation
        if not sku or not name or not category or not cost_price or not selling_price:
            flash('Please fill in all required fields.', 'warning')
            return render_template('products/form.html', action='Edit', product=product)

        # Check unique SKU if SKU changed
        if sku != product.sku and Product.query.filter_by(sku=sku).first():
            flash(f'SKU "{sku}" already exists. Please choose a unique SKU.', 'warning')
            return render_template('products/form.html', action='Edit', product=product)

        try:
            cost = Decimal(cost_price)
            sell = Decimal(selling_price)
            if cost < 0 or sell < 0:
                raise ValueError()
        except (ValueError, ArithmeticError):
            flash('Please enter valid numeric price fields.', 'warning')
            return render_template('products/form.html', action='Edit', product=product)

        try:
            product.sku = sku
            product.name = name
            product.category = category
            product.cost_price = cost
            product.selling_price = sell
            product.description = description
            
            # Update matching inventory details
            if product.inventory:
                product.inventory.reorder_level = reorder_level
                product.inventory.location = location or None
            else:
                # Fallback check if inventory row was somehow missing
                new_inventory = Inventory(
                    product_id=product.id,
                    quantity=0,
                    reorder_level=reorder_level,
                    location=location or None
                )
                db.session.add(new_inventory)

            db.session.commit()
            flash(f'Product "{name}" updated successfully.', 'success')
            return redirect(url_for('products.list_products'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating product: {str(e)}', 'danger')
            return render_template('products/form.html', action='Edit', product=product)

    return render_template('products/form.html', action='Edit', product=product)

@products_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete_product(id):
    """Allows Admin users to delete a product."""
    if current_user.role != 'Admin':
        flash('Permission denied. Admin privileges required to delete products.', 'danger')
        return redirect(url_for('products.list_products'))

    product = Product.query.get_or_404(id)

    # Prevent deletion if the product has transactions or bill references
    # This maintains database integrity and prevents orphaned records
    if product.bill_items.count() > 0:
        flash(f'Cannot delete product "{product.name}". It is associated with existing bills.', 'danger')
        return redirect(url_for('products.list_products'))
        
    if product.transactions.count() > 0:
        flash(f'Cannot delete product "{product.name}". It has historical inventory logs.', 'danger')
        return redirect(url_for('products.list_products'))

    try:
        # Cascade delete takes care of its inventory item row due to SQLAlchemy setup
        db.session.delete(product)
        db.session.commit()
        flash(f'Product "{product.name}" deleted successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting product: {str(e)}', 'danger')

    return redirect(url_for('products.list_products'))

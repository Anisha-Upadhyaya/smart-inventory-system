document.addEventListener('DOMContentLoaded', () => {
    // POS State Management
    let cart = {};

    // DOM Elements Cache
    const searchInput = document.getElementById('product-search-input');
    const resultsContainer = document.getElementById('search-results-container');
    const cartTbody = document.getElementById('cart-tbody');
    const emptyRow = document.getElementById('empty-cart-row');
    const clearCartBtn = document.getElementById('clear-cart-btn');
    const checkoutBtn = document.getElementById('checkout-btn');
    
    // Customer Info & Summary Elements
    const customerNameInput = document.getElementById('customer_name');
    const customerPhoneInput = document.getElementById('customer_phone');
    const paymentModeSelect = document.getElementById('payment_mode');
    const discountInput = document.getElementById('discount-input');
    const taxInput = document.getElementById('tax-input');
    
    const summarySubtotal = document.getElementById('summary-subtotal');
    const summaryTotal = document.getElementById('summary-total');

    // CSRF Token Cache
    const csrfToken = document.getElementById('csrf-token').getAttribute('content');

    // -------------------------------------------------------------
    // Live Search Autocomplete Functions
    // -------------------------------------------------------------
    let debounceTimer;
    searchInput.addEventListener('input', () => {
        clearTimeout(debounceTimer);
        const query = searchInput.value.trim();
        
        if (query.length < 2) {
            resultsContainer.classList.add('d-none');
            return;
        }

        debounceTimer = setTimeout(() => {
            fetch(`/billing/search-products?q=${encodeURIComponent(query)}`)
                .then(res => res.json())
                .then(products => {
                    resultsContainer.innerHTML = '';
                    if (products.length === 0) {
                        const emptyDiv = document.createElement('div');
                        emptyDiv.className = 'list-group-item text-muted small p-2';
                        emptyDiv.textContent = 'No matching products found.';
                        resultsContainer.appendChild(emptyDiv);
                    } else {
                        products.forEach(p => {
                            const btn = document.createElement('button');
                            btn.type = 'button';
                            btn.className = 'list-group-item list-group-item-action search-item-row d-flex justify-content-between align-items-center border-bottom';
                            btn.innerHTML = `
                                <div>
                                    <div class="fw-semibold small">${p.name}</div>
                                    <small class="text-muted text-uppercase fs-8">${p.sku}</small>
                                </div>
                                <div class="text-end">
                                    <span class="badge bg-primary-subtle text-primary">$${p.selling_price.toFixed(2)}</span>
                                    <small class="d-block text-muted fs-8 mt-1">Stock: ${p.stock}</small>
                                </div>
                            `;
                            btn.addEventListener('click', () => addProductToCart(p));
                            resultsContainer.appendChild(btn);
                        });
                    }
                    resultsContainer.classList.remove('d-none');
                })
                .catch(err => console.error('Error fetching autocomplete results:', err));
        }, 200);
    });

    // Close results dropdown on outside clicks
    document.addEventListener('click', (e) => {
        if (!searchInput.contains(e.target) && !resultsContainer.contains(e.target)) {
            resultsContainer.classList.add('d-none');
        }
    });

    // -------------------------------------------------------------
    // Cart Manipulation Functions
    // -------------------------------------------------------------
    function addProductToCart(product) {
        // Clear search UI
        searchInput.value = '';
        resultsContainer.classList.add('d-none');

        if (product.stock <= 0) {
            alert(`"${product.name}" is out of stock!`);
            return;
        }

        if (cart[product.id]) {
            // Item exists in cart, increment quantity if stock allows
            if (cart[product.id].quantity >= product.stock) {
                alert(`Insufficient stock. Maximum available quantity for "${product.name}" is ${product.stock}.`);
                return;
            }
            cart[product.id].quantity += 1;
        } else {
            // Add new item to cart
            cart[product.id] = {
                id: product.id,
                name: product.name,
                sku: product.sku,
                price: product.selling_price,
                stock: product.stock,
                quantity: 1
            };
        }

        renderCart();
    }

    function updateQuantity(productId, newQty) {
        const item = cart[productId];
        if (!item) return;

        newQty = parseInt(newQty);
        if (isNaN(newQty) || newQty <= 0) {
            delete cart[productId];
        } else if (newQty > item.stock) {
            alert(`Insufficient stock. Maximum available quantity is ${item.stock}.`);
            item.quantity = item.stock;
        } else {
            item.quantity = newQty;
        }

        renderCart();
    }

    function removeCartItem(productId) {
        delete cart[productId];
        renderCart();
    }

    clearCartBtn.addEventListener('click', () => {
        if (Object.keys(cart).length === 0) return;
        if (confirm('Are you sure you want to clear the shopping cart?')) {
            cart = {};
            renderCart();
        }
    });

    // -------------------------------------------------------------
    // Rendering & Calculation Engine
    // -------------------------------------------------------------
    function renderCart() {
        // Clear non-template items
        const itemRows = cartTbody.querySelectorAll('tr:not(#empty-cart-row)');
        itemRows.forEach(row => row.remove());

        const cartKeys = Object.keys(cart);
        if (cartKeys.length === 0) {
            emptyRow.classList.remove('d-none');
            updateTotals(0);
            return;
        }

        emptyRow.classList.add('d-none');
        let subtotal = 0;

        cartKeys.forEach(key => {
            const item = cart[key];
            const itemSubtotal = item.price * item.quantity;
            subtotal += itemSubtotal;

            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td class="ps-3">
                    <div class="fw-semibold text-dark fs-7.5">${item.name}</div>
                    <small class="text-muted text-uppercase fs-8">SKU: ${item.sku} | Max: ${item.stock}</small>
                </td>
                <td class="text-center text-dark fs-7.5">$${item.price.toFixed(2)}</td>
                <td class="text-center">
                    <div class="input-group input-group-sm justify-content-center mx-auto" style="max-width: 130px;">
                        <button type="button" class="btn btn-outline-secondary py-0 px-2 btn-minus" data-id="${item.id}">-</button>
                        <input type="number" class="form-control text-center py-0 px-1 qty-input" data-id="${item.id}" value="${item.quantity}" min="1" max="${item.stock}">
                        <button type="button" class="btn btn-outline-secondary py-0 px-2 btn-plus" data-id="${item.id}">+</button>
                    </div>
                </td>
                <td class="text-end fw-semibold text-dark fs-7.5">$${itemSubtotal.toFixed(2)}</td>
                <td class="pe-3 text-end">
                    <button type="button" class="btn btn-link text-danger p-0 border-0 btn-remove" data-id="${item.id}">
                        <i class="bi bi-trash-fill fs-6"></i>
                    </button>
                </td>
            `;

            // Bind Row Listeners
            tr.querySelector('.btn-minus').addEventListener('click', () => updateQuantity(item.id, item.quantity - 1));
            tr.querySelector('.btn-plus').addEventListener('click', () => updateQuantity(item.id, item.quantity + 1));
            tr.querySelector('.qty-input').addEventListener('change', (e) => updateQuantity(item.id, e.target.value));
            tr.querySelector('.btn-remove').addEventListener('click', () => removeCartItem(item.id));

            cartTbody.appendChild(tr);
        });

        updateTotals(subtotal);
    }

    function updateTotals(subtotal) {
        summarySubtotal.textContent = `$${subtotal.toFixed(2)}`;

        let discount = parseFloat(discountInput.value) || 0;
        let tax = parseFloat(taxInput.value) || 0;

        // Validation limits
        if (discount < 0) { discount = 0; discountInput.value = '0.00'; }
        if (tax < 0) { tax = 0; taxInput.value = '0.0'; }

        const netAfterDiscount = Math.max(0, subtotal - discount);
        const taxAmount = netAfterDiscount * (tax / 100);
        const total = netAfterDiscount + taxAmount;

        summaryTotal.textContent = `$${total.toFixed(2)}`;
    }

    // Trigger recalculations on parameter adjustments
    discountInput.addEventListener('input', () => {
        const sub = parseFloat(summarySubtotal.textContent.replace('$', '')) || 0;
        updateTotals(sub);
    });
    taxInput.addEventListener('input', () => {
        const sub = parseFloat(summarySubtotal.textContent.replace('$', '')) || 0;
        updateTotals(sub);
    });

    // -------------------------------------------------------------
    // Checkout Post Pipeline
    // -------------------------------------------------------------
    checkoutBtn.addEventListener('click', () => {
        const cartKeys = Object.keys(cart);
        if (cartKeys.length === 0) {
            alert('Your shopping cart is empty.');
            return;
        }

        // Format items payload
        const items = cartKeys.map(key => ({
            product_id: cart[key].id,
            quantity: cart[key].quantity
        }));

        const payload = {
            customer_name: customerNameInput.value.trim(),
            customer_phone: customerPhoneInput.value.trim(),
            payment_mode: paymentModeSelect.value,
            discount: parseFloat(discountInput.value) || 0,
            tax: parseFloat(taxInput.value) || 0,
            items: items
        };

        checkoutBtn.disabled = true;
        checkoutBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Processing...';

        fetch('/billing/checkout', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRF-Token': csrfToken
            },
            body: JSON.stringify(payload)
        })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                // Clear cart state
                cart = {};
                renderCart();
                customerNameInput.value = '';
                customerPhoneInput.value = '';
                discountInput.value = '0.00';
                taxInput.value = '0.0';
                paymentModeSelect.value = 'Cash';

                // Fetch receipt html template for print dialogs modal
                fetch(`/sales/${data.bill_id}`)
                    .then(res => res.text())
                    .then(html => {
                        document.getElementById('receipt-modal-body').innerHTML = html;
                        // Display checkout printable modal
                        const modal = new bootstrap.Modal(document.getElementById('receiptModal'));
                        modal.show();
                    });
            } else {
                if (data.errors) {
                    alert('Transaction rejected:\n' + data.errors.join('\n'));
                } else {
                    alert('Transaction failed: ' + (data.message || 'Unknown error'));
                }
            }
        })
        .catch(err => {
            console.error('Checkout error:', err);
            alert('A network error occurred while processing the checkout.');
        })
        .finally(() => {
            checkoutBtn.disabled = false;
            checkoutBtn.innerHTML = '<i class="bi bi-receipt me-2"></i>Process Transaction';
        });
    });
});

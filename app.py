from flask import Flask, render_template, request, redirect, url_for, session, flash
import database
from io import BytesIO
import openpyxl
from openpyxl.utils import get_column_letter

app = Flask(__name__)
app.secret_key = "mysecretkey123"  # Use a secure secret key in production.


def admin_required():
    return session.get('user_role') == 'admin' and 'username' in session


def customer_required():
    return session.get('user_role') == 'customer' and 'customer_id' in session


# Initialize database tables and sample data when application starts.
try:
    database.create_tables()
except Exception as error:
    print(f"Database initialization error: {error}")


@app.route('/', methods=['GET', 'POST'])
def login():
    """Login route for users."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('login.html')

        try:
            if database.validate_user(username, password):
                session['username'] = username
                session['user_role'] = 'admin'
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid username or password.', 'error')
        except Exception as err:
            flash(f'Database error: {err}', 'error')

    return render_template('login.html')


@app.route('/customer/login', methods=['GET', 'POST'])
def customer_login():
    """Customer login route."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('customer_login.html')
        try:
            customer_id = database.validate_customer(username, password)
            if customer_id:
                session['customer_id'] = customer_id
                session['customer_username'] = username
                session['user_role'] = 'customer'
                return redirect(url_for('customer_panel'))
            else:
                flash('Invalid customer credentials.', 'error')
        except Exception as err:
            flash(f'Database error: {err}', 'error')
    return render_template('customer_login.html')


@app.route('/customer/register', methods=['GET', 'POST'])
def customer_register():
    """Customer registration route."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()

        if not username or not password or not full_name:
            flash('Username, full name and password are required.', 'error')
            return render_template('customer_register.html')

        try:
            if database.customer_exists(username):
                flash('Customer username already exists.', 'error')
            else:
                customer_id = database.add_customer(username, password, full_name, email)
                flash('Registration successful. Please log in.', 'success')
                return redirect(url_for('customer_login'))
        except Exception as err:
            flash(f'Unable to register customer: {err}', 'error')
    return render_template('customer_register.html')


@app.route('/customer/logout')
def customer_logout():
    """Customer logout route."""
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('customer_login'))


@app.route('/dashboard')
def dashboard():
    """Show a simple dashboard with product count."""
    if not admin_required():
        return redirect(url_for('login'))
    try:
        stats = database.get_dashboard_stats()
        return render_template(
            'dashboard.html',
            username=session['username'],
            total_products=stats['total_products'],
            total_customers=stats['total_customers'],
            total_orders=stats['total_orders'],
            pending_orders=stats['pending_orders'],
            pending_supplier_requests=stats['pending_supplier_requests'],
            total_revenue=stats['total_revenue'],
            total_value=stats['total_value'],
            low_stock_count=stats['low_stock_count'],
            recent_products=stats['recent_products']
        )
    except Exception as err:
        flash(f'Unable to load dashboard: {err}', 'error')
        return render_template('dashboard.html', username=session.get('username'), total_products=0, total_value=0.0, low_stock_count=0, recent_products=[], total_customers=0, total_orders=0, pending_orders=0, pending_supplier_requests=0, total_revenue=0.0)


@app.route('/customer/shop')
def customer_shop():
    """Show available products to logged-in customers."""
    if not customer_required():
        return redirect(url_for('customer_login'))
    search_text = request.args.get('search', '').strip()
    try:
        products = database.get_available_products(search_text or None)
        return render_template('customer_products.html', username=session.get('customer_username'), products=products, search_text=search_text)
    except Exception as err:
        flash(f'Unable to load products: {err}', 'error')
        return render_template('customer_products.html', username=session.get('customer_username'), products=[], search_text=search_text)


@app.route('/customer/panel')
def customer_panel():
    return customer_shop()


@app.route('/customer/place_order', methods=['POST'])
def customer_place_order():
    """Handle product order submission from a customer."""
    if not customer_required():
        return redirect(url_for('customer_login'))

    product_id = request.form.get('product_id', '').strip()
    quantity = request.form.get('quantity', '').strip()

    if not product_id or not quantity:
        flash('Please select a product and quantity.', 'error')
        return redirect(url_for('customer_shop'))

    try:
        order_id, status = database.place_customer_order(session['customer_id'], int(product_id), int(quantity))
        if status == 'Pending Approval':
            flash(f'Order #{order_id} has been placed and is pending your approval.', 'success')
        else:
            flash(f'Order #{order_id} has insufficient stock. Supplier request created.', 'success')
    except ValueError as err:
        flash(str(err), 'error')
    except Exception as err:
        flash(f'Unable to place order: {err}', 'error')

    return redirect(url_for('customer_orders'))


@app.route('/customer/orders')
def customer_orders():
    """Show the logged-in customer's order history."""
    if not customer_required():
        return redirect(url_for('customer_login'))

    try:
        orders = database.get_customer_orders(session['customer_id'])
        return render_template('customer_orders.html', username=session.get('customer_username'), orders=orders)
    except Exception as err:
        flash(f'Unable to load order history: {err}', 'error')
        return render_template('customer_orders.html', username=session.get('customer_username'), orders=[])


@app.route('/admin/orders')
def admin_orders():
    """Admin order management page."""
    if not admin_required():
        return redirect(url_for('login'))
    try:
        orders = database.get_all_orders()
        return render_template('admin_orders.html', username=session['username'], orders=orders)
    except Exception as err:
        flash(f'Unable to load orders: {err}', 'error')
        return render_template('admin_orders.html', username=session['username'], orders=[])


@app.route('/admin/orders/approve/<int:order_id>')
def approve_order(order_id):
    """Approve a pending customer order."""
    if not admin_required():
        return redirect(url_for('login'))
    try:
        success = database.approve_order(order_id)
        if success:
            flash(f'Order #{order_id} approved.', 'success')
        else:
            flash(f'Unable to approve order #{order_id}. Check stock levels.', 'error')
    except Exception as err:
        flash(f'Unable to approve order: {err}', 'error')
    return redirect(url_for('admin_orders'))


@app.route('/admin/orders/reject/<int:order_id>')
def reject_order_route(order_id):
    """Reject a customer order."""
    if not admin_required():
        return redirect(url_for('login'))
    try:
        database.reject_order(order_id)
        flash(f'Order #{order_id} rejected.', 'success')
    except Exception as err:
        flash(f'Unable to reject order: {err}', 'error')
    return redirect(url_for('admin_orders'))


@app.route('/admin/supplier_requests')
def admin_supplier_requests():
    """Admin supplier restock request page."""
    if not admin_required():
        return redirect(url_for('login'))
    try:
        requests = database.get_all_supplier_requests()
        return render_template('admin_supplier_requests.html', username=session['username'], requests=requests)
    except Exception as err:
        flash(f'Unable to load supplier requests: {err}', 'error')
        return render_template('admin_supplier_requests.html', username=session['username'], requests=[])


@app.route('/supplier/panel')
def supplier_panel():
    """Dedicated supplier panel page for restock requests."""
    if not admin_required():
        return redirect(url_for('login'))
    try:
        requests = database.get_all_supplier_requests()
        return render_template('supplier_panel.html', username=session['username'], requests=requests)
    except Exception as err:
        flash(f'Unable to load supplier panel: {err}', 'error')
        return render_template('supplier_panel.html', username=session['username'], requests=[])


@app.route('/supplier/panel/receive/<int:request_id>')
def supplier_panel_receive(request_id):
    """Mark supplier request received from supplier panel."""
    if not admin_required():
        return redirect(url_for('login'))
    try:
        success = database.mark_supplier_request_received(request_id)
        if success:
            flash(f'Supplier request #{request_id} marked as received.', 'success')
        else:
            flash(f'Unable to process supplier request #{request_id}.', 'error')
    except Exception as err:
        flash(f'Unable to process supplier request: {err}', 'error')
    return redirect(url_for('supplier_panel'))


@app.route('/admin/supplier_requests/receive/<int:request_id>')
def receive_supplier_request(request_id):
    """Mark a supplier request as received and update inventory."""
    if not admin_required():
        return redirect(url_for('login'))
    try:
        success = database.mark_supplier_request_received(request_id)
        if success:
            flash(f'Supplier request #{request_id} marked as received.', 'success')
        else:
            flash(f'Unable to process supplier request #{request_id}.', 'error')
    except Exception as err:
        flash(f'Unable to process supplier request: {err}', 'error')
    return redirect(url_for('admin_supplier_requests'))


@app.route('/admin/transactions')
def admin_transactions():
    """Admin transaction history page."""
    if not admin_required():
        return redirect(url_for('login'))
    try:
        transactions = database.get_all_transactions()
        return render_template('admin_transactions.html', username=session['username'], transactions=transactions)
    except Exception as err:
        flash(f'Unable to load transactions: {err}', 'error')
        return render_template('admin_transactions.html', username=session['username'], transactions=[])


@app.route('/products', methods=['GET', 'POST'])
def products():
    """Display products page and handle search."""
    if not admin_required():
        return redirect(url_for('login'))
    search_text = request.args.get('search', '').strip()
    stock_status = request.args.get('stock_status') or None  # values: in, low, out
    # pagination & sorting
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 12))
    sort_by = request.args.get('sort_by', 'id')
    sort_order = request.args.get('sort_order', 'asc')
    try:
        total = database.get_products_count(search_text or None, stock_status)
        products = database.get_all_products(search_text or None, stock_status, page, per_page, sort_by, sort_order)
        total_pages = max(1, (total + per_page - 1) // per_page)
        return render_template('products.html', username=session['username'], products=products, search_text=search_text, selected_stock=stock_status, page=page, per_page=per_page, total=total, total_pages=total_pages, sort_by=sort_by, sort_order=sort_order)
    except Exception as err:
        flash(f'Unable to load products: {err}', 'error')
        return render_template('products.html', username=session['username'], products=[], search_text=search_text, selected_stock=None, page=1, per_page=per_page, total=0, total_pages=1, sort_by=sort_by, sort_order=sort_order)


@app.route('/add_product', methods=['POST'])
def add_product():
    """Handle create product form submission."""
    if not admin_required():
        return redirect(url_for('login'))

    product_id = request.form.get('product_id', '').strip()
    product_name = request.form.get('product_name', '').strip()
    quantity = request.form.get('quantity', '').strip()
    price = request.form.get('price', '').strip()

    if not product_id or not product_name or not quantity or not price:
        flash('All product fields are required.', 'error')
        return redirect(url_for('products'))

    category = request.form.get('category', '').strip()
    supplier = request.form.get('supplier', '').strip()
    try:
        product_id_value = int(product_id)
        quantity_value = int(quantity)
        price_value = float(price)
        database.add_product(product_id_value, product_name, quantity_value, price_value, category, supplier)
        flash('Product added successfully.', 'success')
    except ValueError:
        flash('Product ID and Quantity must be integers, and Price must be a number.', 'error')
    except Exception as err:
        flash(f'Unable to add product: {err}', 'error')

    return redirect(url_for('products'))


@app.route('/update_product', methods=['POST'])
def update_product():
    """Handle update product form submission."""
    if not admin_required():
        return redirect(url_for('login'))

    product_id = request.form.get('edit_product_id', '').strip()
    product_name = request.form.get('edit_product_name', '').strip()
    quantity = request.form.get('edit_quantity', '').strip()
    price = request.form.get('edit_price', '').strip()

    if not product_id or not product_name or not quantity or not price:
        flash('All product fields are required for update.', 'error')
        return redirect(url_for('products'))

    category = request.form.get('edit_category', '').strip()
    supplier = request.form.get('edit_supplier', '').strip()
    try:
        product_id_value = int(product_id)
        quantity_value = int(quantity)
        price_value = float(price)
        database.update_product(product_id_value, product_name, quantity_value, price_value, category, supplier)
        flash('Product updated successfully.', 'success')
    except ValueError:
        flash('Product ID and Quantity must be integers, and Price must be a number.', 'error')
    except Exception as err:
        flash(f'Unable to update product: {err}', 'error')

    return redirect(url_for('products'))


@app.route('/delete_product/<product_id>')
def delete_product(product_id):
    """Delete product by ID."""
    if not admin_required():
        return redirect(url_for('login'))

    try:
        database.delete_product(product_id)
        flash('Product deleted successfully.', 'success')
    except Exception as err:
        flash(f'Unable to delete product: {err}', 'error')

    return redirect(url_for('products'))


@app.route('/product/<int:product_id>')
def product_details(product_id):
    """Show product details page."""
    if not admin_required():
        return redirect(url_for('login'))
    try:
        prod = database.get_product_by_id(product_id)
        if not prod:
            flash('Product not found.', 'error')
            return redirect(url_for('products'))
        return render_template('product_details.html', username=session['username'], product=prod)
    except Exception as err:
        flash(f'Unable to load product details: {err}', 'error')
        return redirect(url_for('products'))


@app.route('/reports')
def reports():
    """Reports page: low stock and inventory value."""
    if not admin_required():
        return redirect(url_for('login'))
    try:
        low_stock = database.get_low_stock_report()
        inventory_report = database.get_inventory_value_report()
        return render_template('reports.html', username=session['username'], low_stock=low_stock, inventory_report=inventory_report)
    except Exception as err:
        flash(f'Unable to load reports: {err}', 'error')
        return render_template('reports.html', username=session.get('username'), low_stock=[], inventory_report={'rows':[], 'total_inventory_value':0.0})


@app.route('/reports/export/low_stock.csv')
def export_low_stock_csv():
    """Export low-stock report as CSV."""
    if not admin_required():
        return redirect(url_for('login'))
    import csv
    from io import StringIO
    try:
        rows = database.get_low_stock_report()
        si = StringIO()
        cw = csv.writer(si)
        cw.writerow(['Product ID','Product Name','Quantity','Price','Category','Supplier'])
        for r in rows:
            cw.writerow([r[0], r[1], r[2], float(r[3]) if r[3] is not None else 0.0, r[4] or '', r[5] or ''])
        output = si.getvalue()
        return (output, 200, {'Content-Type':'text/csv; charset=utf-8', 'Content-Disposition':'attachment; filename=low_stock_report.csv'})
    except Exception as err:
        flash(f'Unable to export low-stock CSV: {err}', 'error')
        return redirect(url_for('reports'))


@app.route('/reports/export/low_stock.xlsx')
def export_low_stock_xlsx():
    """Export low-stock report as Excel (.xlsx)."""
    if not admin_required():
        return redirect(url_for('login'))
    try:
        rows = database.get_low_stock_report()
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Low Stock'
        headers = ['Product ID','Product Name','Quantity','Price','Category','Supplier']
        ws.append(headers)
        for r in rows:
            ws.append([r[0], r[1], r[2], float(r[3]) if r[3] is not None else 0.0, r[4] or '', r[5] or ''])
        for i, _ in enumerate(headers, start=1):
            ws.column_dimensions[get_column_letter(i)].width = 18
        bio = BytesIO()
        wb.save(bio)
        bio.seek(0)
        return (bio.getvalue(), 200, {'Content-Type':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'Content-Disposition':'attachment; filename=low_stock_report.xlsx'})
    except Exception as err:
        flash(f'Unable to export low-stock XLSX: {err}', 'error')
        return redirect(url_for('reports'))


@app.route('/reports/export/inventory_value.xlsx')
def export_inventory_xlsx():
    """Export inventory value report as Excel (.xlsx)."""
    if not admin_required():
        return redirect(url_for('login'))
    try:
        report = database.get_inventory_value_report()
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Inventory Value'
        headers = ['Product ID','Product Name','Quantity','Price','Total Value']
        ws.append(headers)
        for r in report['rows']:
            ws.append([r[0], r[1], r[2], float(r[3]) if r[3] is not None else 0.0, float(r[4]) if r[4] is not None else 0.0])
        ws.append([])
        ws.append(['', '', '', 'Total Inventory Value', float(report['total_inventory_value'])])
        for i, _ in enumerate(headers, start=1):
            ws.column_dimensions[get_column_letter(i)].width = 18
        bio = BytesIO()
        wb.save(bio)
        bio.seek(0)
        return (bio.getvalue(), 200, {'Content-Type':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'Content-Disposition':'attachment; filename=inventory_value_report.xlsx'})
    except Exception as err:
        flash(f'Unable to export inventory XLSX: {err}', 'error')
        return redirect(url_for('reports'))


@app.route('/products/export/products.xlsx')
def export_products_xlsx():
    """Export all products as Excel (.xlsx)."""
    if not admin_required():
        return redirect(url_for('login'))
    try:
        # respect current filters and sorting passed via query string
        search_text = request.args.get('search', '').strip() or None
        stock_status = request.args.get('stock_status') or None
        sort_by = request.args.get('sort_by', 'id')
        sort_order = request.args.get('sort_order', 'asc')
        # Fetch ALL matching products (ignore UI pagination). We pass a very large
        # `per_page` value so database layer returns all filtered/sorted rows.
        products = database.get_all_products(search_text, stock_status, page=1, per_page=10000000, sort_by=sort_by, sort_order=sort_order)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Products'
        headers = ['Product ID','Product Name','Category','Supplier','Quantity','Price']
        ws.append(headers)
        for p in products:
            ws.append([p[0], p[1], p[4] or '', p[5] or '', p[2], float(p[3]) if p[3] is not None else 0.0])
        for i, _ in enumerate(headers, start=1):
            ws.column_dimensions[get_column_letter(i)].width = 20
        bio = BytesIO()
        wb.save(bio)
        bio.seek(0)
        return (bio.getvalue(), 200, {'Content-Type':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'Content-Disposition':'attachment; filename=products_export.xlsx'})
    except Exception as err:
        flash(f'Unable to export products XLSX: {err}', 'error')
        return redirect(url_for('products'))


@app.route('/reports/export/inventory_value.csv')
def export_inventory_csv():
    """Export inventory value report as CSV."""
    if 'username' not in session:
        return redirect(url_for('login'))
    import csv
    from io import StringIO
    try:
        report = database.get_inventory_value_report()
        si = StringIO()
        cw = csv.writer(si)
        cw.writerow(['Product ID','Product Name','Quantity','Price','Total Value'])
        for r in report['rows']:
            cw.writerow([r[0], r[1], r[2], float(r[3]) if r[3] is not None else 0.0, float(r[4]) if r[4] is not None else 0.0])
        cw.writerow([])
        cw.writerow(['', '', '', 'Total Inventory Value', float(report['total_inventory_value'])])
        output = si.getvalue()
        return (output, 200, {'Content-Type':'text/csv; charset=utf-8', 'Content-Disposition':'attachment; filename=inventory_value_report.csv'})
    except Exception as err:
        flash(f'Unable to export inventory CSV: {err}', 'error')
        return redirect(url_for('reports'))


@app.route('/add_category', methods=['POST'])
def add_category():
    """Handle add category form submission."""
    if not admin_required():
        return redirect(url_for('login'))

    category_id = request.form.get('new_category_id', '').strip()
    category_name = request.form.get('new_category_name', '').strip()

    if not category_id or not category_name:
        flash('Category ID and Name are required.', 'error')
        return redirect(url_for('products'))

    try:
        category_id_val = int(category_id)
        database.add_category(category_id_val, category_name)
        flash(f'Category "{category_name}" added successfully.', 'success')
    except ValueError:
        flash('Category ID must be an integer.', 'error')
    except Exception as err:
        flash(f'Unable to add category: {err}', 'error')

    return redirect(url_for('products'))


@app.route('/delete_category/<category_id>')
def delete_category(category_id):
    """Delete category by ID."""
    if not admin_required():
        return redirect(url_for('login'))

    try:
        database.delete_category(int(category_id))
        flash('Category deleted successfully.', 'success')
    except Exception as err:
        flash(f'Unable to delete category: {err}', 'error')

    return redirect(url_for('products'))


@app.route('/add_supplier', methods=['POST'])
def add_supplier():
    """Handle add supplier form submission."""
    if not admin_required():
        return redirect(url_for('login'))

    supplier_id = request.form.get('new_supplier_id', '').strip()
    supplier_name = request.form.get('new_supplier_name', '').strip()
    contact_info = request.form.get('new_supplier_contact', '').strip()

    if not supplier_id or not supplier_name:
        flash('Supplier ID and Name are required.', 'error')
        return redirect(url_for('products'))

    try:
        supplier_id_val = int(supplier_id)
        database.add_supplier(supplier_id_val, supplier_name, contact_info)
        flash(f'Supplier "{supplier_name}" added successfully.', 'success')
    except ValueError:
        flash('Supplier ID must be an integer.', 'error')
    except Exception as err:
        flash(f'Unable to add supplier: {err}', 'error')

    return redirect(url_for('products'))


@app.route('/delete_supplier/<supplier_id>')
def delete_supplier(supplier_id):
    """Delete supplier by ID."""
    if not admin_required():
        return redirect(url_for('login'))

    try:
        database.delete_supplier(int(supplier_id))
        flash('Supplier deleted successfully.', 'success')
    except Exception as err:
        flash(f'Unable to delete supplier: {err}', 'error')

    return redirect(url_for('products'))


@app.route('/logout')
def logout():
    """Logout route clears the session."""
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))


if __name__ == '__main__':
    app.run(debug=True)
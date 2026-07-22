# Inventory Management System

A simple inventory management system built with Flask and SQLite Database for a Database Systems course project.

## Project Structure

- `app.py` - Flask backend application and routing.
- `database.py` - SQLite connection, table creation, CRUD helper functions.
- `templates/` - HTML pages for login, dashboard, and products.
- `static/style.css` - CSS styling for the UI.
- `static/script.js` - JavaScript for product editing and interaction.
- `requirements.txt` - Python dependencies.
- `query_products.py` - Script to query and display products from database.

## Features

- User login with a default admin account.
# Inventory Management System (Flask + Oracle)

This project is a simple, presentation-ready Inventory Management System built with Flask and Oracle Database. The design is intentionally beginner-friendly while demonstrating proper database structure and a professional dashboard UI for a university Database Systems course project.

## What I changed / added

- Dashboard statistics: Total Products, Total Inventory Value, Low Stock Count, Recently Added Products
- Product categories and suppliers (with proper FK relationships)
- Supplier management CRUD routes
- Stock status highlighting (low stock rows in red)
- Search and filters: search by name, filter by category and stock status
- Reports page: Low Stock Report and Inventory Value Report
- Product details page
- Database schema improvements: `DATE_ADDED` column, proper primary and foreign keys
- Helper functions in `database.py` for reports and dashboard

## Updated Database Schema (Oracle SQL)

-- Categories
CREATE TABLE CATEGORIES (
  CATEGORY_ID NUMBER PRIMARY KEY,
  CATEGORY_NAME VARCHAR2(100) UNIQUE
);

-- Suppliers
CREATE TABLE SUPPLIERS (
  SUPPLIER_ID NUMBER PRIMARY KEY,
  SUPPLIER_NAME VARCHAR2(150),
  CONTACT_INFO VARCHAR2(200)
);

-- Products (note DATE_ADDED)
CREATE TABLE PRODUCTS (
  PRODUCT_ID NUMBER PRIMARY KEY,
  PRODUCT_NAME VARCHAR2(200) NOT NULL,
  CATEGORY_ID NUMBER,
  SUPPLIER_ID NUMBER,
  PRICE NUMBER(10,2) DEFAULT 0,
  DATE_ADDED DATE DEFAULT SYSDATE,
  CONSTRAINT fk_prod_cat FOREIGN KEY (CATEGORY_ID) REFERENCES CATEGORIES(CATEGORY_ID),
  CONSTRAINT fk_prod_sup FOREIGN KEY (SUPPLIER_ID) REFERENCES SUPPLIERS(SUPPLIER_ID)
);

-- Inventory (separate table to track quantities)
CREATE TABLE INVENTORY (
  PRODUCT_ID NUMBER PRIMARY KEY,
  QUANTITY NUMBER DEFAULT 0,
  CONSTRAINT fk_inv_prod FOREIGN KEY (PRODUCT_ID) REFERENCES PRODUCTS(PRODUCT_ID)
);

## Key Oracle SQL queries (used in `database.py`)

- Get all products with optional filters:
SELECT p.PRODUCT_ID, p.PRODUCT_NAME, NVL(i.QUANTITY,0) AS QUANTITY, p.PRICE, c.CATEGORY_NAME, s.SUPPLIER_NAME, p.CATEGORY_ID, p.SUPPLIER_ID, p.DATE_ADDED
FROM PRODUCTS p
LEFT JOIN INVENTORY i ON p.PRODUCT_ID = i.PRODUCT_ID
LEFT JOIN CATEGORIES c ON p.CATEGORY_ID = c.CATEGORY_ID
LEFT JOIN SUPPLIERS s ON p.SUPPLIER_ID = s.SUPPLIER_ID
WHERE -- optional filters appended
ORDER BY p.PRODUCT_ID;

- Dashboard totals (value):
SELECT NVL(SUM(NVL(i.QUANTITY,0) * NVL(p.PRICE,0)),0) FROM PRODUCTS p LEFT JOIN INVENTORY i ON p.PRODUCT_ID = i.PRODUCT_ID;

- Low stock report:
SELECT p.PRODUCT_ID, p.PRODUCT_NAME, NVL(i.QUANTITY,0) AS QUANTITY, p.PRICE, c.CATEGORY_NAME, s.SUPPLIER_NAME
FROM PRODUCTS p
LEFT JOIN INVENTORY i ON p.PRODUCT_ID = i.PRODUCT_ID
LEFT JOIN CATEGORIES c ON p.CATEGORY_ID = c.CATEGORY_ID
LEFT JOIN SUPPLIERS s ON p.SUPPLIER_ID = s.SUPPLIER_ID
WHERE NVL(i.QUANTITY,0) <= :threshold
ORDER BY i.QUANTITY ASC;

## Integration & Setup (step-by-step)

1. Ensure you have Python 3.10+ installed and an Oracle Database accessible (local, Docker, or cloud). The app uses `oracledb` Python driver.

2. Create and activate virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure Oracle connection via environment variables (recommended). Create a `.env` file or export variables:
```bash
export ORACLE_HOST=localhost
export ORACLE_PORT=1521
export ORACLE_SERVICE=XEPDB1
export ORACLE_USER=system
export ORACLE_PASSWORD=oracle123
```
Alternatively, edit `database.py` connection defaults (not recommended for production).

5. Start the Flask app (it will create missing tables automatically when it first connects to Oracle):
```bash
python app.py
```

6. Open your browser at `http://127.0.0.1:5000` and login using the default admin account:

- Username: admin
- Password: admin123

## Files changed / added

- `database.py` — added `DATE_ADDED`, dashboard and report helper functions, and filtering support
- `app.py` — updated `dashboard` and `products` routes; added `product_details` and `reports` routes
- `templates/dashboard.html` — upgraded dashboard UI and recent products table
- `templates/products.html` — added category/stock filters and low-stock highlighting
- `templates/reports.html` — new reports page
- `templates/product_details.html` — new product details page
- `static/style.css` — refined UI and low-stock styles
- `static/script.js` — preserved edit form behavior

## Notes for presentation

- The schema uses separate `PRODUCTS` and `INVENTORY` tables to demonstrate normalization and proper PK/FK usage.
- The UI highlights low-stock items and provides a reports page suitable for viva demonstration.
- Code contains inline comments (see `database.py` and `app.py`) to explain the logic for easy explanation.

If you'd like, I can:
- Add export (CSV) buttons for reports,
- Add pagination or sorting on the product table,
- Improve the mobile responsiveness further.

---

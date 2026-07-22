import oracledb
from dotenv import load_dotenv
import os

# Load environment variables from .env file
load_dotenv()

# Oracle Database 21c XE connection details (host/port/service)
ORACLE_HOST = os.getenv('ORACLE_HOST', 'localhost')
ORACLE_PORT = os.getenv('ORACLE_PORT', '1521')
ORACLE_SERVICE = os.getenv('ORACLE_SERVICE', 'XEPDB1')
DB_USER = os.getenv('ORACLE_USER', 'system')
DB_PASSWORD = os.getenv('ORACLE_PASSWORD', 'oracle123')

def _build_dsn():
    return f"{ORACLE_HOST}:{ORACLE_PORT}/{ORACLE_SERVICE}"

def get_connection():
    """Return a new Oracle database connection using oracledb.

    Connects using host/port/service style DSN. The oracledb driver
    runs in thin mode by default and does not require Oracle Instant Client.
    """
    try:
        dsn = _build_dsn()
        connection = oracledb.connect(user=DB_USER, password=DB_PASSWORD, dsn=dsn)
        return connection
    except oracledb.Error as err:
        print(f"Oracle connection failed: {err}")
        print("Make sure:")
        print("1. Oracle Database 21c XE is running and reachable")
        print("2. Docker container 'oracle-xe' is running and port 1521 is forwarded")
        print(f"3. Connection details are correct: {DB_USER}/(password) on {ORACLE_SERVICE}")
        print(f"4. DSN used: { _build_dsn() }")
        raise RuntimeError(f"Oracle connection failed: {err}")


def table_exists(cursor, table_name):
    """Check if table exists in Oracle."""
    cursor.execute("SELECT table_name FROM user_tables WHERE table_name = :1", (table_name.upper(),))
    return cursor.fetchone() is not None


def column_exists(cursor, table_name, column_name):
    """Check if column exists for a table in Oracle."""
    cursor.execute(
        "SELECT column_name FROM user_tab_cols WHERE table_name = :1 AND column_name = :2",
        (table_name.upper(), column_name.upper())
    )
    return cursor.fetchone() is not None


def sequence_exists(cursor, sequence_name):
    """Check if a sequence exists in Oracle."""
    cursor.execute(
        "SELECT sequence_name FROM user_sequences WHERE sequence_name = :1",
        (sequence_name.upper(),)
    )
    return cursor.fetchone() is not None


def get_next_sequence_value(sequence_name):
    """Get the next value from an Oracle sequence."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(f"SELECT {sequence_name}.NEXTVAL FROM DUAL")
        return int(cursor.fetchone()[0])
    finally:
        cursor.close()
        conn.close()


def get_all_categories():
    """Return all categories as (CATEGORY_ID, CATEGORY_NAME)"""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT CATEGORY_ID, CATEGORY_NAME FROM CATEGORIES ORDER BY CATEGORY_ID")
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_all_suppliers():
    """Return all suppliers as (SUPPLIER_ID, SUPPLIER_NAME)"""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT SUPPLIER_ID, SUPPLIER_NAME FROM SUPPLIERS ORDER BY SUPPLIER_ID")
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def add_category(category_id, category_name):
    """Insert a new category."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO CATEGORIES (CATEGORY_ID, CATEGORY_NAME) VALUES (:1, :2)",
            (category_id, category_name)
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def delete_category(category_id):
    """Delete a category by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM CATEGORIES WHERE CATEGORY_ID = :1", (category_id,))
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def add_supplier(supplier_id, supplier_name, contact_info=''):
    """Insert a new supplier."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO SUPPLIERS (SUPPLIER_ID, SUPPLIER_NAME, CONTACT_INFO) VALUES (:1, :2, :3)",
            (supplier_id, supplier_name, contact_info)
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def delete_supplier(supplier_id):
    """Delete a supplier by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM SUPPLIERS WHERE SUPPLIER_ID = :1", (supplier_id,))
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def create_tables():
    """Create all inventory management tables if they do not exist."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Create USERS table
        if not table_exists(cursor, 'USERS'):
            cursor.execute(
                """
                CREATE TABLE USERS (
                    USERNAME VARCHAR2(50) PRIMARY KEY,
                    PASSWORD VARCHAR2(100)
                )
                """
            )
            conn.commit()
            print("✓ USERS table created")

        # Create CATEGORIES table
        if not table_exists(cursor, 'CATEGORIES'):
            cursor.execute(
                """
                CREATE TABLE CATEGORIES (
                    CATEGORY_ID NUMBER PRIMARY KEY,
                    CATEGORY_NAME VARCHAR2(100) UNIQUE
                )
                """
            )
            conn.commit()
            print("✓ CATEGORIES table created")

        # Create SUPPLIERS table
        if not table_exists(cursor, 'SUPPLIERS'):
            cursor.execute(
                """
                CREATE TABLE SUPPLIERS (
                    SUPPLIER_ID NUMBER PRIMARY KEY,
                    SUPPLIER_NAME VARCHAR2(150),
                    CONTACT_INFO VARCHAR2(200)
                )
                """
            )
            conn.commit()
            print("✓ SUPPLIERS table created")

        # Create PRODUCTS table with text CATEGORY and SUPPLIER fields
        if not table_exists(cursor, 'PRODUCTS'):
            cursor.execute(
                """
                CREATE TABLE PRODUCTS (
                    PRODUCT_ID NUMBER PRIMARY KEY,
                    PRODUCT_NAME VARCHAR2(200) NOT NULL,
                    CATEGORY VARCHAR2(100),
                    SUPPLIER VARCHAR2(100),
                    PRICE NUMBER(10,2) DEFAULT 0,
                    DATE_ADDED DATE DEFAULT SYSDATE
                )
                """
            )
            conn.commit()
            print("✓ PRODUCTS table created")

        # Add missing text columns for categories and suppliers if the legacy table exists.
        if table_exists(cursor, 'PRODUCTS'):
            if not column_exists(cursor, 'PRODUCTS', 'CATEGORY'):
                cursor.execute("ALTER TABLE PRODUCTS ADD (CATEGORY VARCHAR2(100))")
                conn.commit()
                print("✓ Added CATEGORY column to PRODUCTS")
            if not column_exists(cursor, 'PRODUCTS', 'SUPPLIER'):
                cursor.execute("ALTER TABLE PRODUCTS ADD (SUPPLIER VARCHAR2(100))")
                conn.commit()
                print("✓ Added SUPPLIER column to PRODUCTS")
            if not column_exists(cursor, 'PRODUCTS', 'DATE_ADDED'):
                cursor.execute("ALTER TABLE PRODUCTS ADD (DATE_ADDED DATE DEFAULT SYSDATE)")
                conn.commit()
                print("✓ Added DATE_ADDED column to PRODUCTS")
            if column_exists(cursor, 'PRODUCTS', 'CATEGORY_ID') and column_exists(cursor, 'CATEGORIES', 'CATEGORY_ID'):
                cursor.execute(
                    "UPDATE PRODUCTS p SET CATEGORY = (SELECT c.CATEGORY_NAME FROM CATEGORIES c WHERE c.CATEGORY_ID = p.CATEGORY_ID) WHERE p.CATEGORY IS NULL AND p.CATEGORY_ID IS NOT NULL"
                )
                conn.commit()
                print("✓ Migrated CATEGORY values from CATEGORY_ID")
            if column_exists(cursor, 'PRODUCTS', 'SUPPLIER_ID') and column_exists(cursor, 'SUPPLIERS', 'SUPPLIER_ID'):
                cursor.execute(
                    "UPDATE PRODUCTS p SET SUPPLIER = (SELECT s.SUPPLIER_NAME FROM SUPPLIERS s WHERE s.SUPPLIER_ID = p.SUPPLIER_ID) WHERE p.SUPPLIER IS NULL AND p.SUPPLIER_ID IS NOT NULL"
                )
                conn.commit()
                print("✓ Migrated SUPPLIER values from SUPPLIER_ID")

        # Create INVENTORY table
        if not table_exists(cursor, 'INVENTORY'):
            cursor.execute(
                """
                CREATE TABLE INVENTORY (
                    PRODUCT_ID NUMBER PRIMARY KEY,
                    QUANTITY NUMBER DEFAULT 0,
                    CONSTRAINT fk_inv_prod FOREIGN KEY (PRODUCT_ID) REFERENCES PRODUCTS(PRODUCT_ID)
                )
                """
            )
            conn.commit()
            print("✓ INVENTORY table created")

        # Create CUSTOMERS table and sequence
        if not sequence_exists(cursor, 'CUSTOMER_SEQ'):
            cursor.execute("CREATE SEQUENCE CUSTOMER_SEQ START WITH 1001 INCREMENT BY 1 NOCACHE NOCYCLE")
            conn.commit()
            print("✓ CUSTOMER_SEQ created")
        if not table_exists(cursor, 'CUSTOMERS'):
            cursor.execute(
                """
                CREATE TABLE CUSTOMERS (
                    CUSTOMER_ID NUMBER PRIMARY KEY,
                    USERNAME VARCHAR2(50) UNIQUE NOT NULL,
                    PASSWORD VARCHAR2(100) NOT NULL,
                    FULL_NAME VARCHAR2(150) NOT NULL,
                    EMAIL VARCHAR2(150),
                    CREATED_AT DATE DEFAULT SYSDATE
                )
                """
            )
            conn.commit()
            print("✓ CUSTOMERS table created")

        # Create ORDERS table for customer order headers
        if not sequence_exists(cursor, 'ORDER_SEQ'):
            cursor.execute("CREATE SEQUENCE ORDER_SEQ START WITH 2001 INCREMENT BY 1 NOCACHE NOCYCLE")
            conn.commit()
            print("✓ ORDER_SEQ created")
        if not table_exists(cursor, 'ORDERS'):
            cursor.execute(
                """
                CREATE TABLE ORDERS (
                    ORDER_ID NUMBER PRIMARY KEY,
                    CUSTOMER_ID NUMBER NOT NULL,
                    ORDER_DATE DATE DEFAULT SYSDATE,
                    STATUS VARCHAR2(20) DEFAULT 'Pending Supplier',
                    TOTAL_AMOUNT NUMBER(12,2) DEFAULT 0,
                    CONSTRAINT fk_orders_cust FOREIGN KEY (CUSTOMER_ID) REFERENCES CUSTOMERS(CUSTOMER_ID)
                )
                """
            )
            conn.commit()
            print("✓ ORDERS table created")
        else:
            if not column_exists(cursor, 'ORDERS', 'CUSTOMER_ID'):
                cursor.execute("ALTER TABLE ORDERS ADD (CUSTOMER_ID NUMBER)")
                conn.commit()
                print("✓ Added CUSTOMER_ID column to ORDERS")
            if not column_exists(cursor, 'ORDERS', 'STATUS'):
                cursor.execute("ALTER TABLE ORDERS ADD (STATUS VARCHAR2(20) DEFAULT 'Pending Supplier')")
                conn.commit()
                print("✓ Added STATUS column to ORDERS")
            if not column_exists(cursor, 'ORDERS', 'TOTAL_AMOUNT'):
                cursor.execute("ALTER TABLE ORDERS ADD (TOTAL_AMOUNT NUMBER(12,2) DEFAULT 0)")
                conn.commit()
                print("✓ Added TOTAL_AMOUNT column to ORDERS")

        # Create ORDER_ITEMS table
        if not sequence_exists(cursor, 'ORDER_ITEM_SEQ'):
            cursor.execute("CREATE SEQUENCE ORDER_ITEM_SEQ START WITH 3001 INCREMENT BY 1 NOCACHE NOCYCLE")
            conn.commit()
            print("✓ ORDER_ITEM_SEQ created")
        if not table_exists(cursor, 'ORDER_ITEMS'):
            cursor.execute(
                """
                CREATE TABLE ORDER_ITEMS (
                    ORDER_ITEM_ID NUMBER PRIMARY KEY,
                    ORDER_ID NUMBER NOT NULL,
                    PRODUCT_ID NUMBER NOT NULL,
                    QUANTITY NUMBER NOT NULL,
                    UNIT_PRICE NUMBER(10,2) NOT NULL,
                    TOTAL_PRICE NUMBER(12,2) NOT NULL,
                    CONSTRAINT fk_orderitems_order FOREIGN KEY (ORDER_ID) REFERENCES ORDERS(ORDER_ID),
                    CONSTRAINT fk_orderitems_prod FOREIGN KEY (PRODUCT_ID) REFERENCES PRODUCTS(PRODUCT_ID)
                )
                """
            )
            conn.commit()
            print("✓ ORDER_ITEMS table created")

        # Create SUPPLIER_REQUESTS table and sequence
        if not sequence_exists(cursor, 'SUPPLIER_REQUEST_SEQ'):
            cursor.execute("CREATE SEQUENCE SUPPLIER_REQUEST_SEQ START WITH 4001 INCREMENT BY 1 NOCACHE NOCYCLE")
            conn.commit()
            print("✓ SUPPLIER_REQUEST_SEQ created")
        if not table_exists(cursor, 'SUPPLIER_REQUESTS'):
            cursor.execute(
                """
                CREATE TABLE SUPPLIER_REQUESTS (
                    REQUEST_ID NUMBER PRIMARY KEY,
                    PRODUCT_ID NUMBER NOT NULL,
                    SUPPLIER_NAME VARCHAR2(150),
                    REQUESTED_QUANTITY NUMBER NOT NULL,
                    REQUEST_DATE DATE DEFAULT SYSDATE,
                    STATUS VARCHAR2(20) DEFAULT 'Pending',
                    CONSTRAINT fk_suppreq_prod FOREIGN KEY (PRODUCT_ID) REFERENCES PRODUCTS(PRODUCT_ID)
                )
                """
            )
            conn.commit()
            print("✓ SUPPLIER_REQUESTS table created")

        # Create TRANSACTIONS table and sequence
        if not sequence_exists(cursor, 'TRANSACTION_SEQ'):
            cursor.execute("CREATE SEQUENCE TRANSACTION_SEQ START WITH 5001 INCREMENT BY 1 NOCACHE NOCYCLE")
            conn.commit()
            print("✓ TRANSACTION_SEQ created")
        if not table_exists(cursor, 'TRANSACTIONS'):
            cursor.execute(
                """
                CREATE TABLE TRANSACTIONS (
                    TRANSACTION_ID NUMBER PRIMARY KEY,
                    ORDER_ID NUMBER NOT NULL,
                    CUSTOMER_ID NUMBER NOT NULL,
                    AMOUNT NUMBER(12,2) NOT NULL,
                    PAYMENT_STATUS VARCHAR2(20) DEFAULT 'Unpaid',
                    TRANSACTION_DATE DATE DEFAULT SYSDATE,
                    CONSTRAINT fk_transactions_order FOREIGN KEY (ORDER_ID) REFERENCES ORDERS(ORDER_ID),
                    CONSTRAINT fk_transactions_customer FOREIGN KEY (CUSTOMER_ID) REFERENCES CUSTOMERS(CUSTOMER_ID)
                )
                """
            )
            conn.commit()
            print("✓ TRANSACTIONS table created")

        # Create SALES table
        if not table_exists(cursor, 'SALES'):
            cursor.execute(
                """
                CREATE TABLE SALES (
                    SALE_ID NUMBER PRIMARY KEY,
                    SALE_DATE DATE DEFAULT SYSDATE,
                    PRODUCT_ID NUMBER,
                    QUANTITY NUMBER,
                    TOTAL_AMOUNT NUMBER(12,2),
                    CONSTRAINT fk_sales_prod FOREIGN KEY (PRODUCT_ID) REFERENCES PRODUCTS(PRODUCT_ID)
                )
                """
            )
            conn.commit()
            print("✓ SALES table created")

        # Insert default admin user if missing
        cursor.execute("SELECT COUNT(*) FROM USERS WHERE USERNAME = :1", ('admin',))
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                "INSERT INTO USERS (USERNAME, PASSWORD) VALUES (:1, :2)",
                ("admin", "admin123")
            )
            conn.commit()
            print("✓ Default admin user created")

        # Insert sample categories if missing
        cursor.execute("SELECT COUNT(*) FROM CATEGORIES")
        if cursor.fetchone()[0] == 0:
            categories = [(1, 'Beverage'), (2, 'Accessories'), (3, 'Electronics')]
            cursor.executemany("INSERT INTO CATEGORIES (CATEGORY_ID, CATEGORY_NAME) VALUES (:1, :2)", categories)
            conn.commit()
            print("✓ Sample categories inserted")

        # Insert sample suppliers if missing
        cursor.execute("SELECT COUNT(*) FROM SUPPLIERS")
        if cursor.fetchone()[0] == 0:
            suppliers = [(1, 'Acme Beverages', 'acme@example.com'), (2, 'Gadgets Co', 'gadgets@example.com')]
            cursor.executemany("INSERT INTO SUPPLIERS (SUPPLIER_ID, SUPPLIER_NAME, CONTACT_INFO) VALUES (:1, :2, :3)", suppliers)
            conn.commit()
            print("✓ Sample suppliers inserted")

        # Insert sample customers if missing
        cursor.execute("SELECT COUNT(*) FROM CUSTOMERS")
        if cursor.fetchone()[0] == 0:
            customer_ids = []
            cursor.execute("SELECT CUSTOMER_SEQ.NEXTVAL FROM DUAL")
            customer_id = cursor.fetchone()[0]
            cursor.execute(
                "INSERT INTO CUSTOMERS (CUSTOMER_ID, USERNAME, PASSWORD, FULL_NAME, EMAIL) VALUES (:1, :2, :3, :4, :5)",
                (customer_id, 'customer1', 'customer123', 'Jane Doe', 'jane@example.com')
            )
            conn.commit()
            print("✓ Sample customer inserted")

        # Insert sample products if missing
        cursor.execute("SELECT COUNT(*) FROM PRODUCTS")
        if cursor.fetchone()[0] == 0:
            products = [
                (1, 'Pepsi', 'Beverages', 'Acme Beverages', 120.00),
                (2, 'Coke', 'Beverages', 'Acme Beverages', 100.00),
                (3, 'Wireless Mouse', 'Electronics', 'Gadgets Co', 12.50)
            ]
            cursor.executemany("INSERT INTO PRODUCTS (PRODUCT_ID, PRODUCT_NAME, CATEGORY, SUPPLIER, PRICE) VALUES (:1, :2, :3, :4, :5)", products)
            conn.commit()
            print("✓ Sample products inserted")

        # Populate INVENTORY if empty
        cursor.execute("SELECT COUNT(*) FROM INVENTORY")
        if cursor.fetchone()[0] == 0:
            inventory = [(1, 50), (2, 30), (3, 35)]
            cursor.executemany("INSERT INTO INVENTORY (PRODUCT_ID, QUANTITY) VALUES (:1, :2)", inventory)
            conn.commit()
            print("✓ Inventory populated")

    except Exception as e:
        print(f"Error creating tables: {e}")
        raise
    finally:
        cursor.close()
        conn.close()


def validate_user(username, password):
    """Validate login credentials against the USERS table."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT COUNT(*) FROM USERS WHERE USERNAME = :1 AND PASSWORD = :2",
            (username, password)
        )
        return cursor.fetchone()[0] == 1
    finally:
        cursor.close()
        conn.close()


def validate_customer(username, password):
    """Validate a customer and return their customer id if valid."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT CUSTOMER_ID FROM CUSTOMERS WHERE USERNAME = :1 AND PASSWORD = :2",
            (username, password)
        )
        row = cursor.fetchone()
        return int(row[0]) if row else None
    finally:
        cursor.close()
        conn.close()


def customer_exists(username):
    """Return True if a customer username already exists."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM CUSTOMERS WHERE USERNAME = :1", (username,))
        return cursor.fetchone()[0] > 0
    finally:
        cursor.close()
        conn.close()


def add_customer(username, password, full_name, email=''):
    """Insert a new customer record and return the customer ID."""
    customer_id = get_next_sequence_value('CUSTOMER_SEQ')
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO CUSTOMERS (CUSTOMER_ID, USERNAME, PASSWORD, FULL_NAME, EMAIL) VALUES (:1, :2, :3, :4, :5)",
            (customer_id, username, password, full_name, email)
        )
        conn.commit()
        return customer_id
    finally:
        cursor.close()
        conn.close()


def get_customer_by_id(customer_id):
    """Return customer information for a given customer ID."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT CUSTOMER_ID, USERNAME, FULL_NAME, EMAIL, CREATED_AT FROM CUSTOMERS WHERE CUSTOMER_ID = :1",
            (customer_id,)
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def get_available_products(search_text=None):
    """Return products that customers can order, including available inventory."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        base = (
            "SELECT p.PRODUCT_ID, p.PRODUCT_NAME, NVL(i.QUANTITY,0) AS QUANTITY, p.PRICE, p.CATEGORY, p.SUPPLIER "
            "FROM PRODUCTS p LEFT JOIN INVENTORY i ON p.PRODUCT_ID = i.PRODUCT_ID "
        )
        params = {}
        where_clauses = []
        if search_text:
            params['like_text'] = f"%{search_text}%"
            where_clauses.append("(UPPER(p.PRODUCT_NAME) LIKE UPPER(:like_text) OR UPPER(p.CATEGORY) LIKE UPPER(:like_text) OR UPPER(p.SUPPLIER) LIKE UPPER(:like_text))")
        if where_clauses:
            base += " WHERE " + " AND ".join(where_clauses)
        base += " ORDER BY p.PRODUCT_ID ASC"
        cursor.execute(base, params)
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_product_quantity(product_id):
    """Return current available inventory for a product."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT NVL(QUANTITY,0) FROM INVENTORY WHERE PRODUCT_ID = :1", (product_id,))
        row = cursor.fetchone()
        return int(row[0]) if row else 0
    finally:
        cursor.close()
        conn.close()


def create_supplier_request(product_id, supplier_name, requested_quantity):
    """Insert a supplier restock request."""
    request_id = get_next_sequence_value('SUPPLIER_REQUEST_SEQ')
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO SUPPLIER_REQUESTS (REQUEST_ID, PRODUCT_ID, SUPPLIER_NAME, REQUESTED_QUANTITY) VALUES (:1, :2, :3, :4)",
            (request_id, product_id, supplier_name, requested_quantity)
        )
        conn.commit()
        return request_id
    finally:
        cursor.close()
        conn.close()


def place_customer_order(customer_id, product_id, quantity):
    """Create customer order, validate inventory, and record transaction."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT NVL(QUANTITY,0) FROM INVENTORY WHERE PRODUCT_ID = :1", (product_id,))
        row = cursor.fetchone()
        available_qty = int(row[0]) if row else 0

        cursor.execute("SELECT PRICE, SUPPLIER FROM PRODUCTS WHERE PRODUCT_ID = :1", (product_id,))
        product = cursor.fetchone()
        if not product:
            raise ValueError('Product not found')
        unit_price, supplier_name = product
        supplier_name = supplier_name or 'Unknown Supplier'

        requested_qty = int(quantity)
        if requested_qty <= 0:
            raise ValueError('Order quantity must be greater than zero.')

        total_amount = float(unit_price or 0) * requested_qty
        order_status = 'Pending Approval' if available_qty >= requested_qty else 'Pending Supplier'

        order_id = get_next_sequence_value('ORDER_SEQ')
        cursor.execute(
            "INSERT INTO ORDERS (ORDER_ID, CUSTOMER_ID, ORDER_DATE, STATUS, TOTAL_AMOUNT) VALUES (:1, :2, SYSDATE, :3, :4)",
            (order_id, customer_id, order_status, total_amount)
        )

        order_item_id = get_next_sequence_value('ORDER_ITEM_SEQ')
        cursor.execute(
            "INSERT INTO ORDER_ITEMS (ORDER_ITEM_ID, ORDER_ID, PRODUCT_ID, QUANTITY, UNIT_PRICE, TOTAL_PRICE) VALUES (:1, :2, :3, :4, :5, :6)",
            (order_item_id, order_id, product_id, requested_qty, unit_price, total_amount)
        )

        if order_status == 'Pending Supplier':
            create_supplier_request(product_id, supplier_name, requested_qty)

        conn.commit()
        return order_id, order_status
    finally:
        cursor.close()
        conn.close()


def get_customer_orders(customer_id):
    """Return all customer orders with product details."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT o.ORDER_ID, o.ORDER_DATE, o.STATUS, o.TOTAL_AMOUNT, oi.QUANTITY, oi.UNIT_PRICE, p.PRODUCT_NAME, NVL(t.PAYMENT_STATUS,'Unpaid') "
            "FROM ORDERS o "
            "JOIN ORDER_ITEMS oi ON o.ORDER_ID = oi.ORDER_ID "
            "JOIN PRODUCTS p ON oi.PRODUCT_ID = p.PRODUCT_ID "
            "LEFT JOIN TRANSACTIONS t ON o.ORDER_ID = t.ORDER_ID "
            "WHERE o.CUSTOMER_ID = :1 ORDER BY o.ORDER_DATE DESC",
            (customer_id,)
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_all_orders():
    """Return all customer orders for admin review."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT o.ORDER_ID, o.ORDER_DATE, o.STATUS, o.TOTAL_AMOUNT, c.USERNAME, c.FULL_NAME, p.PRODUCT_NAME, oi.QUANTITY "
            "FROM ORDERS o "
            "JOIN CUSTOMERS c ON o.CUSTOMER_ID = c.CUSTOMER_ID "
            "JOIN ORDER_ITEMS oi ON o.ORDER_ID = oi.ORDER_ID "
            "JOIN PRODUCTS p ON oi.PRODUCT_ID = p.PRODUCT_ID "
            "ORDER BY o.ORDER_DATE DESC"
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def approve_order(order_id):
    """Approve a pending order and deduct inventory if available."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT o.STATUS, o.CUSTOMER_ID, oi.PRODUCT_ID, oi.QUANTITY "
            "FROM ORDERS o JOIN ORDER_ITEMS oi ON o.ORDER_ID = oi.ORDER_ID "
            "WHERE o.ORDER_ID = :1",
            (order_id,)
        )
        row = cursor.fetchone()
        if not row:
            return False
        current_status, customer_id, product_id, order_qty = row
        if current_status == 'Approved':
            return True

        cursor.execute("SELECT NVL(QUANTITY,0) FROM INVENTORY WHERE PRODUCT_ID = :1", (product_id,))
        inventory_row = cursor.fetchone()
        available_qty = int(inventory_row[0]) if inventory_row else 0
        if available_qty < order_qty:
            return False

        updated_qty = available_qty - order_qty
        cursor.execute(
            "MERGE INTO INVENTORY dest USING (SELECT :1 AS PRODUCT_ID, :2 AS QUANTITY FROM DUAL) src ON (dest.PRODUCT_ID = src.PRODUCT_ID) "
            "WHEN MATCHED THEN UPDATE SET dest.QUANTITY = src.QUANTITY "
            "WHEN NOT MATCHED THEN INSERT (PRODUCT_ID, QUANTITY) VALUES (src.PRODUCT_ID, src.QUANTITY)",
            (product_id, updated_qty)
        )
        cursor.execute("UPDATE ORDERS SET STATUS = 'Approved' WHERE ORDER_ID = :1", (order_id,))

        cursor.execute("SELECT TOTAL_AMOUNT FROM ORDERS WHERE ORDER_ID = :1", (order_id,))
        order_total = float(cursor.fetchone()[0] or 0)
        transaction_id = get_next_sequence_value('TRANSACTION_SEQ')
        cursor.execute(
            "INSERT INTO TRANSACTIONS (TRANSACTION_ID, ORDER_ID, CUSTOMER_ID, AMOUNT, PAYMENT_STATUS, TRANSACTION_DATE) VALUES (:1, :2, :3, :4, :5, SYSDATE)",
            (transaction_id, order_id, customer_id, order_total, 'Paid')
        )
        conn.commit()
        return True
    finally:
        cursor.close()
        conn.close()


def reject_order(order_id):
    """Reject a customer order."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE ORDERS SET STATUS = 'Rejected' WHERE ORDER_ID = :1", (order_id,))
        conn.commit()
        return True
    finally:
        cursor.close()
        conn.close()


def get_all_supplier_requests():
    """Return all supplier restock requests."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT r.REQUEST_ID, r.PRODUCT_ID, p.PRODUCT_NAME, r.SUPPLIER_NAME, r.REQUESTED_QUANTITY, r.REQUEST_DATE, r.STATUS "
            "FROM SUPPLIER_REQUESTS r "
            "JOIN PRODUCTS p ON r.PRODUCT_ID = p.PRODUCT_ID "
            "ORDER BY r.REQUEST_DATE DESC"
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def mark_supplier_request_received(request_id):
    """Mark supplier request received and update inventory."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT PRODUCT_ID, REQUESTED_QUANTITY FROM SUPPLIER_REQUESTS WHERE REQUEST_ID = :1 AND STATUS != 'Received'",
            (request_id,)
        )
        row = cursor.fetchone()
        if not row:
            return False
        product_id, requested_quantity = row
        cursor.execute(
            "MERGE INTO INVENTORY dest USING (SELECT :1 AS PRODUCT_ID, :2 AS QUANTITY FROM DUAL) src ON (dest.PRODUCT_ID = src.PRODUCT_ID) "
            "WHEN MATCHED THEN UPDATE SET dest.QUANTITY = NVL(dest.QUANTITY,0) + src.QUANTITY "
            "WHEN NOT MATCHED THEN INSERT (PRODUCT_ID, QUANTITY) VALUES (src.PRODUCT_ID, src.QUANTITY)",
            (product_id, requested_quantity)
        )
        cursor.execute("UPDATE SUPPLIER_REQUESTS SET STATUS = 'Received' WHERE REQUEST_ID = :1", (request_id,))
        conn.commit()
        return True
    finally:
        cursor.close()
        conn.close()


def get_all_transactions():
    """Return all transaction records."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT t.TRANSACTION_ID, t.ORDER_ID, t.CUSTOMER_ID, c.USERNAME, t.AMOUNT, t.PAYMENT_STATUS, t.TRANSACTION_DATE "
            "FROM TRANSACTIONS t "
            "JOIN CUSTOMERS c ON t.CUSTOMER_ID = c.CUSTOMER_ID "
            "ORDER BY t.TRANSACTION_DATE DESC"
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_all_products(search_text=None, stock_status=None, page=1, per_page=50, sort_by='id', sort_order='asc'):
    """Return products with optional filters, pagination and sorting.

    Parameters:
      - search_text: substring search on product name, category or supplier
      - stock_status: 'in'|'low'|'out' or None
      - page, per_page: pagination
      - sort_by: 'id','name','qty','price','category','supplier'
      - sort_order: 'asc' or 'desc'
    """
    LOW_STOCK_THRESHOLD = 10
    conn = get_connection()
    cursor = conn.cursor()
    try:
        base = (
            "SELECT p.PRODUCT_ID, p.PRODUCT_NAME, NVL(i.QUANTITY,0) AS QUANTITY, p.PRICE, "
            "p.CATEGORY, p.SUPPLIER "
            "FROM PRODUCTS p "
            "LEFT JOIN INVENTORY i ON p.PRODUCT_ID = i.PRODUCT_ID "
        )

        where_clauses = []
        params = {}

        if search_text:
            params['like_text'] = f"%{search_text}%"
            where_clauses.append(
                "(UPPER(p.PRODUCT_NAME) LIKE UPPER(:like_text) OR UPPER(p.CATEGORY) LIKE UPPER(:like_text) OR UPPER(p.SUPPLIER) LIKE UPPER(:like_text))"
            )

        if stock_status:
            if stock_status == 'in':
                params['low_thresh'] = LOW_STOCK_THRESHOLD
                where_clauses.append("NVL(i.QUANTITY,0) > :low_thresh")
            elif stock_status == 'low':
                params['low_thresh'] = LOW_STOCK_THRESHOLD
                where_clauses.append("NVL(i.QUANTITY,0) <= :low_thresh")
            elif stock_status == 'out':
                where_clauses.append("NVL(i.QUANTITY,0) = 0")

        query = base
        if where_clauses:
            query += " WHERE " + " AND ".join(where_clauses)

        # Sorting mapping
        sort_map = {
            'id': 'p.PRODUCT_ID',
            'name': 'p.PRODUCT_NAME',
            'qty': 'NVL(i.QUANTITY,0)',
            'price': 'p.PRICE',
            'category': 'p.CATEGORY',
            'supplier': 'p.SUPPLIER'
        }
        sort_col = sort_map.get(sort_by, 'p.PRODUCT_ID')
        sort_order_sql = 'ASC' if (str(sort_order).lower() != 'desc') else 'DESC'
        query += f" ORDER BY {sort_col} {sort_order_sql}"

        # Pagination (Oracle OFFSET/FETCH)
        offset = max(0, (int(page) - 1) * int(per_page))
        params['offset'] = offset
        params['limit'] = int(per_page)
        query += " OFFSET :offset ROWS FETCH NEXT :limit ROWS ONLY"

        cursor.execute(query, params)
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_products_count(search_text=None, stock_status=None):
    """Return total count of products matching optional filters (for pagination)."""
    LOW_STOCK_THRESHOLD = 10
    conn = get_connection()
    cursor = conn.cursor()
    try:
        base = "SELECT COUNT(*) FROM PRODUCTS p LEFT JOIN INVENTORY i ON p.PRODUCT_ID = i.PRODUCT_ID"
        where_clauses = []
        params = {}
        if search_text:
            params['like_text'] = f"%{search_text}%"
            where_clauses.append("(UPPER(p.PRODUCT_NAME) LIKE UPPER(:like_text) OR UPPER(p.CATEGORY) LIKE UPPER(:like_text) OR UPPER(p.SUPPLIER) LIKE UPPER(:like_text))")
        if stock_status:
            if stock_status == 'in':
                params['low_thresh'] = LOW_STOCK_THRESHOLD
                where_clauses.append("NVL(i.QUANTITY,0) > :low_thresh")
            elif stock_status == 'low':
                params['low_thresh'] = LOW_STOCK_THRESHOLD
                where_clauses.append("NVL(i.QUANTITY,0) <= :low_thresh")
            elif stock_status == 'out':
                where_clauses.append("NVL(i.QUANTITY,0) = 0")
        query = base
        if where_clauses:
            query += " WHERE " + " AND ".join(where_clauses)
        cursor.execute(query, params)
        return int(cursor.fetchone()[0])
    finally:
        cursor.close()
        conn.close()


def add_product(product_id, name, quantity, price, category='', supplier=''):
    """Insert a new product and inventory record."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO PRODUCTS (PRODUCT_ID, PRODUCT_NAME, CATEGORY, SUPPLIER, PRICE) VALUES (:1, :2, :3, :4, :5)",
            (product_id, name, category or None, supplier or None, price)
        )
        cursor.execute(
            "MERGE INTO INVENTORY dest USING (SELECT :1 AS PRODUCT_ID, :2 AS QUANTITY FROM DUAL) src ON (dest.PRODUCT_ID = src.PRODUCT_ID) "
            "WHEN MATCHED THEN UPDATE SET dest.QUANTITY = src.QUANTITY WHEN NOT MATCHED THEN INSERT (PRODUCT_ID, QUANTITY) VALUES (src.PRODUCT_ID, src.QUANTITY)",
            (product_id, quantity)
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def update_product(product_id, name, quantity, price, category='', supplier=''):
    """Update product and inventory info."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE PRODUCTS SET PRODUCT_NAME = :1, CATEGORY = :2, SUPPLIER = :3, PRICE = :4 WHERE PRODUCT_ID = :5",
            (name, category or None, supplier or None, price, product_id)
        )
        cursor.execute(
            "MERGE INTO INVENTORY dest USING (SELECT :1 AS PRODUCT_ID, :2 AS QUANTITY FROM DUAL) src ON (dest.PRODUCT_ID = src.PRODUCT_ID) "
            "WHEN MATCHED THEN UPDATE SET dest.QUANTITY = src.QUANTITY WHEN NOT MATCHED THEN INSERT (PRODUCT_ID, QUANTITY) VALUES (src.PRODUCT_ID, src.QUANTITY)",
            (product_id, quantity)
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def delete_product(product_id):
    """Delete a product from PRODUCTS and INVENTORY by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM INVENTORY WHERE PRODUCT_ID = :1", (product_id,))
        cursor.execute("DELETE FROM PRODUCTS WHERE PRODUCT_ID = :1", (product_id,))
        conn.commit()
    finally:
        cursor.close()
        conn.close()
def get_product_by_id(product_id):
    """Return a single product row by PRODUCT_ID, including inventory/category/supplier."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT p.PRODUCT_ID, p.PRODUCT_NAME, NVL(i.QUANTITY,0) AS QUANTITY, p.PRICE, p.CATEGORY, p.SUPPLIER
            FROM PRODUCTS p
            LEFT JOIN INVENTORY i ON p.PRODUCT_ID = i.PRODUCT_ID
            WHERE p.PRODUCT_ID = :1
            """,
            (product_id,)
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def get_dashboard_stats(low_stock_threshold=10, recent_limit=5):
    """Return dashboard statistics for admin overview."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM PRODUCTS")
        total_products = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM CUSTOMERS")
        total_customers = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM ORDERS")
        total_orders = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM ORDERS WHERE STATUS LIKE 'Pending%'")
        pending_orders = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM SUPPLIER_REQUESTS WHERE STATUS = 'Pending'")
        pending_supplier_requests = cursor.fetchone()[0]

        cursor.execute(
            "SELECT NVL(SUM(AMOUNT),0) FROM TRANSACTIONS WHERE PAYMENT_STATUS = 'Paid'"
        )
        total_revenue = cursor.fetchone()[0]

        cursor.execute(
            "SELECT NVL(SUM(NVL(i.QUANTITY,0) * NVL(p.PRICE,0)),0) FROM PRODUCTS p LEFT JOIN INVENTORY i ON p.PRODUCT_ID = i.PRODUCT_ID"
        )
        total_value = cursor.fetchone()[0]

        cursor.execute(
            "SELECT COUNT(*) FROM PRODUCTS p LEFT JOIN INVENTORY i ON p.PRODUCT_ID = i.PRODUCT_ID WHERE NVL(i.QUANTITY,0) <= :1",
            (low_stock_threshold,)
        )
        low_stock_count = cursor.fetchone()[0]

        cursor.execute(
            "SELECT p.PRODUCT_ID, p.PRODUCT_NAME, NVL(i.QUANTITY,0) AS QUANTITY, p.PRICE, p.DATE_ADDED FROM PRODUCTS p LEFT JOIN INVENTORY i ON p.PRODUCT_ID = i.PRODUCT_ID ORDER BY p.DATE_ADDED DESC FETCH FIRST :1 ROWS ONLY",
            (recent_limit,)
        )
        recent_products = cursor.fetchall()

        return {
            'total_products': total_products,
            'total_customers': total_customers,
            'total_orders': total_orders,
            'pending_orders': pending_orders,
            'pending_supplier_requests': pending_supplier_requests,
            'total_revenue': float(total_revenue),
            'total_value': float(total_value),
            'low_stock_count': low_stock_count,
            'recent_products': recent_products
        }
    finally:
        cursor.close()
        conn.close()


def get_low_stock_report(threshold=10):
    """Return products at or below the given low-stock threshold."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT p.PRODUCT_ID, p.PRODUCT_NAME, NVL(i.QUANTITY,0) AS QUANTITY, p.PRICE, p.CATEGORY, p.SUPPLIER FROM PRODUCTS p LEFT JOIN INVENTORY i ON p.PRODUCT_ID = i.PRODUCT_ID WHERE NVL(i.QUANTITY,0) <= :1 ORDER BY i.QUANTITY ASC",
            (threshold,)
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_inventory_value_report():
    """Return total inventory value and breakdown per product."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT p.PRODUCT_ID, p.PRODUCT_NAME, NVL(i.QUANTITY,0) AS QUANTITY, p.PRICE, NVL(i.QUANTITY,0) * NVL(p.PRICE,0) AS TOTAL_VALUE FROM PRODUCTS p LEFT JOIN INVENTORY i ON p.PRODUCT_ID = i.PRODUCT_ID ORDER BY TOTAL_VALUE DESC"
        )
        rows = cursor.fetchall()
        cursor.execute("SELECT NVL(SUM(NVL(i.QUANTITY,0) * NVL(p.PRICE,0)),0) FROM PRODUCTS p LEFT JOIN INVENTORY i ON p.PRODUCT_ID = i.PRODUCT_ID")
        total_inventory_value = cursor.fetchone()[0]
        return {'rows': rows, 'total_inventory_value': float(total_inventory_value)}
    finally:
        cursor.close()
        conn.close()


def print_all_products():
    """Fetch and print all products from Oracle database with category and supplier."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT p.PRODUCT_ID, p.PRODUCT_NAME, NVL(i.QUANTITY,0), p.PRICE, p.CATEGORY, p.SUPPLIER "
            "FROM PRODUCTS p LEFT JOIN INVENTORY i ON p.PRODUCT_ID = i.PRODUCT_ID ORDER BY p.PRODUCT_ID"
        )
        products = cursor.fetchall()

        print("\n" + "="*100)
        print("PRODUCTS IN ORACLE DATABASE")
        print("="*100)
        print(f"{'PRODUCT_ID':<12} {'PRODUCT_NAME':<30} {'QUANTITY':<10} {'PRICE':<10} {'CATEGORY':<20} {'SUPPLIER':<20}")
        print("-"*100)
        for product in products:
            product_id, product_name, quantity, price, category, supplier = product
            print(f"{str(product_id):<12} {product_name:<30} {str(quantity):<10} ${price:<9.2f} {str(category):<20} {str(supplier):<20}")
        print("="*100 + "\n")
    finally:
        cursor.close()
        conn.close()

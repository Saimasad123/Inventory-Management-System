#!/usr/bin/env python3
"""
Script to query and display products from Oracle database.
Run this script to see products in the format:
PRODUCT_ID   PRODUCT_NAME   QUANTITY   PRICE
------------------------------------------------
1            Pepsi          50         120
2            Coke           30         100
"""

import cx_Oracle
import os

# Oracle Database connection details for APEX
DB_USER = os.getenv('ORACLE_USER', 'your_apex_username')
DB_PASSWORD = os.getenv('ORACLE_PASSWORD', 'your_password')
DB_DSN = os.getenv('ORACLE_DSN', 'localhost:1521/XE')

def main():
    try:
        # Connect to Oracle
        connection = cx_Oracle.connect(user=DB_USER, password=DB_PASSWORD, dsn=DB_DSN)
        cursor = connection.cursor()

        # Query all products
        cursor.execute("""
            SELECT PRODUCT_ID, PRODUCT_NAME, QUANTITY, PRICE
            FROM PRODUCTS
            ORDER BY PRODUCT_ID
        """)

        products = cursor.fetchall()

        # Print header
        print("PRODUCT_ID   PRODUCT_NAME   QUANTITY   PRICE")
        print("-" * 50)

        # Print each product
        for product in products:
            product_id, product_name, quantity, price = product
            print(f"{product_id:<12} {product_name:<15} {quantity:<10} {price}")

        cursor.close()
        connection.close()

    except cx_Oracle.Error as error:
        print(f"Error connecting to Oracle database: {error}")
        print("Make sure Oracle Database is running and connection details are correct")

if __name__ == "__main__":
    main()
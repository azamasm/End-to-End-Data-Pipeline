# this script runs the SQL from database_script.sql; it creates the reporting tables, migrates the data, and runs the 3 queries, amazing!!
# LLM use kiya tha for understand sqlite3 and all used commands!

import sqlite3

conn = sqlite3.connect("output/database.db")
cursor = conn.cursor()
conn.execute("PRAGMA foreign_keys = ON")

print("connected to database")
print()

# create reporting tables
print("creating reporting tables...")

cursor.execute("DROP TABLE IF EXISTS rpt_order_line")
cursor.execute("DROP TABLE IF EXISTS rpt_order")
cursor.execute("DROP TABLE IF EXISTS rpt_product")
cursor.execute("DROP TABLE IF EXISTS rpt_customer")
cursor.execute("DROP TABLE IF EXISTS rpt_category")
conn.commit()

cursor.execute("""
    CREATE TABLE rpt_category (
        CategoryID   INTEGER NOT NULL,
        CategoryName TEXT    NOT NULL,
        CONSTRAINT pk_category PRIMARY KEY (CategoryID)
    )
""")

cursor.execute("""
    CREATE TABLE rpt_customer (
        CustomerID   INTEGER NOT NULL,
        CustomerName TEXT    NOT NULL,
        Phone        TEXT,
        Email        TEXT,
        City         TEXT,
        JoinDate     TEXT,
        CONSTRAINT pk_customer PRIMARY KEY (CustomerID)
    )
""")

cursor.execute("""
    CREATE TABLE rpt_product (
        ProductID   INTEGER NOT NULL,
        ProductName TEXT    NOT NULL,
        UnitPrice   REAL,
        CategoryID  INTEGER,
        CONSTRAINT pk_product  PRIMARY KEY (ProductID),
        CONSTRAINT fk_prod_cat FOREIGN KEY (CategoryID) REFERENCES rpt_category(CategoryID)
    )
""")

cursor.execute("""
    CREATE TABLE rpt_order (
        OrderID    INTEGER NOT NULL,
        CustomerID INTEGER,
        OrderDate  TEXT,
        CONSTRAINT pk_order    PRIMARY KEY (OrderID),
        CONSTRAINT fk_ord_cust FOREIGN KEY (CustomerID) REFERENCES rpt_customer(CustomerID)
    )
""")

cursor.execute("""
    CREATE TABLE rpt_order_line (
        OrderID   INTEGER NOT NULL,
        ProductID INTEGER NOT NULL,
        Quantity  INTEGER,
        CONSTRAINT pk_orderline  PRIMARY KEY (OrderID, ProductID),
        CONSTRAINT fk_ol_order   FOREIGN KEY (OrderID)   REFERENCES rpt_order(OrderID),
        CONSTRAINT fk_ol_product FOREIGN KEY (ProductID) REFERENCES rpt_product(ProductID)
    )
""")
conn.commit()
print("tables created")
print()

# migrate data staging to reporting
print("migrating data from staging to reporting... sabr kro...")

# categories (get distinct categories in python, assign IDs ourselves)
cursor.execute("SELECT DISTINCT Category FROM stg_orders WHERE Category IS NOT NULL ORDER BY Category")
categories = cursor.fetchall()
cat_id_map = {}  # maps category name to CategoryID
for i, (cat_name,) in enumerate(categories, start=1):
    cursor.execute("INSERT INTO rpt_category (CategoryID, CategoryName) VALUES (?, ?)", (i, cat_name))
    cat_id_map[cat_name] = i
print("  categories:", len(categories))

# customers
cursor.execute("""
    INSERT INTO rpt_customer (CustomerID, CustomerName, Phone, Email, City, JoinDate)
    SELECT DISTINCT CustomerID, CustomerName, Phone, Email, City, JoinDate
    FROM stg_customers WHERE CustomerID IS NOT NULL
""")
print("  customers:", cursor.rowcount)

# products (get distinct products in python, again assign IDs ourselves
cursor.execute("""
    SELECT ProductName, Category, ROUND(AVG(UnitPrice), 2)
    FROM stg_orders
    GROUP BY ProductName, Category
    ORDER BY ProductName
""")
products = cursor.fetchall()
prod_id_map = {}  # maps product name to ProductID
for i, (prod_name, cat_name, avg_price) in enumerate(products, start=1):
    cat_id = cat_id_map.get(cat_name, None)
    cursor.execute(
        "INSERT INTO rpt_product (ProductID, ProductName, UnitPrice, CategoryID) VALUES (?, ?, ?, ?)",
        (i, prod_name, avg_price, cat_id)
    )
    prod_id_map[prod_name] = i
print("  products:", len(products))

# orders
cursor.execute("""
    INSERT INTO rpt_order (OrderID, CustomerID, OrderDate)
    SELECT DISTINCT OrderID, CustomerID, OrderDate
    FROM stg_orders WHERE OrderID IS NOT NULL
""")
print("  orders:", cursor.rowcount)

# order lines
cursor.execute("SELECT OrderID, ProductName, Quantity FROM stg_orders")
order_rows = cursor.fetchall()
inserted = 0
seen = set()  # track (OrderID, ProductID) pairs to avoid duplicate PK
for (order_id, prod_name, qty) in order_rows:
    prod_id = prod_id_map.get(prod_name)
    if prod_id and (order_id, prod_id) not in seen:
        cursor.execute(
            "INSERT INTO rpt_order_line (OrderID, ProductID, Quantity) VALUES (?, ?, ?)",
            (order_id, prod_id, qty)
        )
        seen.add((order_id, prod_id))
        inserted += 1
print("  order lines:", inserted)

conn.commit()
print()
print("migration done!")
print()


# run the 3 business queries sir jee asked
print("="*55)
print("QUERY 1: Total Revenue in 2025")
print("="*55)
cursor.execute("""
    SELECT
        COUNT(DISTINCT o.OrderID)                 AS total_orders,
        SUM(ol.Quantity)                          AS total_units_sold,
        ROUND(SUM(p.UnitPrice * ol.Quantity), 2)  AS total_revenue_2025
    FROM rpt_order_line ol
    JOIN rpt_order   o ON ol.OrderID   = o.OrderID
    JOIN rpt_product p ON ol.ProductID = p.ProductID
    WHERE strftime('%Y', o.OrderDate) = '2025'
""")
row = cursor.fetchone()
print(f"  Total Orders    : {row[0]}")
print(f"  Total Units Sold: {row[1]}")
print(f"  Total Revenue   : PKR {row[2]:,.2f}")
print()

print("="*55)
print("QUERY 2: Top 5 Customers by Purchase Volume")
print("="*55)
cursor.execute("""
    SELECT c.CustomerName, c.City,
           COUNT(DISTINCT o.OrderID)                AS num_orders,
           SUM(ol.Quantity)                         AS total_items,
           ROUND(SUM(p.UnitPrice * ol.Quantity), 2) AS total_spent
    FROM rpt_customer   c
    JOIN rpt_order      o  ON c.CustomerID = o.CustomerID
    JOIN rpt_order_line ol ON o.OrderID    = ol.OrderID
    JOIN rpt_product    p  ON ol.ProductID = p.ProductID
    GROUP BY c.CustomerID
    ORDER BY total_items DESC
    LIMIT 5
""")
rows = cursor.fetchall()
print(f"  {'Name':<18} {'City':<12} {'Orders':>6} {'Items':>6} {'Spent':>12}")
print(f"  {'-'*18} {'-'*12} {'-'*6} {'-'*6} {'-'*12}")
for r in rows:
    print(f"  {r[0]:<18} {r[1]:<12} {r[2]:>6} {r[3]:>6} PKR {r[4]:>10,.2f}")
print()

print("="*55)
print("QUERY 3: Q1 vs Q4 Monthly Sales Comparison")
print("="*55)
cursor.execute("""
    SELECT strftime('%m', o.OrderDate) AS month_num,
           CASE
               WHEN strftime('%m', o.OrderDate) IN ('01','02','03') THEN 'Q1'
               WHEN strftime('%m', o.OrderDate) IN ('10','11','12') THEN 'Q4'
           END AS quarter,
           COUNT(DISTINCT o.OrderID)                  AS num_orders,
           ROUND(SUM(p.UnitPrice * ol.Quantity), 2)   AS monthly_revenue
    FROM rpt_order       o
    JOIN rpt_order_line  ol ON o.OrderID    = ol.OrderID
    JOIN rpt_product     p  ON ol.ProductID = p.ProductID
    WHERE strftime('%m', o.OrderDate) IN ('01','02','03','10','11','12')
      AND strftime('%Y', o.OrderDate) = '2025'
    GROUP BY strftime('%m', o.OrderDate)
    ORDER BY month_num
""")
rows = cursor.fetchall()
print(f"  {'Month':>5} {'Quarter':>7} {'Orders':>6} {'Revenue':>14}")
print(f"  {'-'*5} {'-'*7} {'-'*6} {'-'*14}")
for r in rows:
    print(f"  {r[0]:>5} {r[1]:>7} {r[2]:>6} PKR {r[3]:>10,.2f}")

# calculate totals for each quarter
q1 = sum(r[3] for r in rows if r[1] == 'Q1')
q4 = sum(r[3] for r in rows if r[1] == 'Q4')
print()
print(f"  Q1 Total: PKR {q1:,.2f}")
print(f"  Q4 Total: PKR {q4:,.2f}")
if q1 > 0:
    change = round((q4 - q1) / q1 * 100, 1)
    print(f"  Change  : {change:+.1f}%")

conn.close()
print()
print("all done jee!")
-- This file has three parts:
--   PART 1: Create the reporting layer tables (normalized, 3NF) bruh
--   PART 2: Move data from staging tables into reporting tables
--   PART 3: The three business queries required by the project

-- ================================================================
-- PART 1: CREATE REPORTING LAYER TABLES
-- ================================================================

-- drop everything first (so we can run this script multiple times without errors)
DROP TABLE IF EXISTS rpt_order_line;
DROP TABLE IF EXISTS rpt_order;
DROP TABLE IF EXISTS rpt_product;
DROP TABLE IF EXISTS rpt_customer;
DROP TABLE IF EXISTS rpt_category;


-- TABLE 1: rpt_category
-- just stores the product categories (CategoryID is the primary key)
CREATE TABLE rpt_category (
    CategoryID   INTEGER  NOT NULL,
    CategoryName TEXT     NOT NULL,
    CONSTRAINT pk_category PRIMARY KEY (CategoryID)
);


-- TABLE 2: rpt_customer
-- one row per customer (CustomerID is the primary key)
CREATE TABLE rpt_customer (
    CustomerID   INTEGER  NOT NULL,
    CustomerName TEXT     NOT NULL,
    Phone        TEXT,
    Email        TEXT,
    City         TEXT,
    JoinDate     TEXT,
    CONSTRAINT pk_customer PRIMARY KEY (CustomerID)
);


-- TABLE 3: rpt_product
-- one row per unique product (CategoryID is a foreign key linking to rpt_category; this removes the transitive dependency)
CREATE TABLE rpt_product (
    ProductID   INTEGER  NOT NULL,
    ProductName TEXT     NOT NULL,
    UnitPrice   REAL,
    CategoryID  INTEGER,
    CONSTRAINT pk_product   PRIMARY KEY (ProductID),
    CONSTRAINT fk_prod_cat  FOREIGN KEY (CategoryID) REFERENCES rpt_category(CategoryID)
);


-- TABLE 4: rpt_order
-- one row per order (an order can have multiple products); CustomerID is foreign key linking to rpt_customer
CREATE TABLE rpt_order (
    OrderID    INTEGER  NOT NULL,
    CustomerID INTEGER,
    OrderDate  TEXT,
    CONSTRAINT pk_order      PRIMARY KEY (OrderID),
    CONSTRAINT fk_ord_cust   FOREIGN KEY (CustomerID) REFERENCES rpt_customer(CustomerID)
);


-- TABLE 5: rpt_order_line
-- this is the junction table that resolves the many-to-many
CREATE TABLE rpt_order_line (
    OrderID    INTEGER  NOT NULL,
    ProductID  INTEGER  NOT NULL,
    Quantity   INTEGER,
    CONSTRAINT pk_orderline   PRIMARY KEY (OrderID, ProductID),
    CONSTRAINT fk_ol_order    FOREIGN KEY (OrderID)   REFERENCES rpt_order(OrderID),
    CONSTRAINT fk_ol_product  FOREIGN KEY (ProductID) REFERENCES rpt_product(ProductID)
);


-- ================================================================
-- PART 2: DATA MIGRATION (Staging to Reporting)
-- ================================================================

-- Step 1: fill rpt_category
INSERT INTO rpt_category (CategoryID, CategoryName)
SELECT
    ROW_NUMBER() OVER (ORDER BY Category) AS CategoryID,
    Category
FROM (
    SELECT DISTINCT Category
    FROM stg_orders
    WHERE Category IS NOT NULL
) temp_table;


-- Step 2: fill rpt_customer
INSERT INTO rpt_customer (CustomerID, CustomerName, Phone, Email, City, JoinDate)
SELECT DISTINCT
    CustomerID,
    CustomerName,
    Phone,
    Email,
    City,
    JoinDate
FROM stg_customers
WHERE CustomerID IS NOT NULL;


-- Step 3: fill rpt_product
INSERT INTO rpt_product (ProductID, ProductName, UnitPrice, CategoryID)
SELECT
    ROW_NUMBER() OVER (ORDER BY s.ProductName) AS ProductID,
    s.ProductName,
    ROUND(AVG(s.UnitPrice), 2)                 AS UnitPrice,
    c.CategoryID
FROM (
    SELECT DISTINCT ProductName, Category, UnitPrice
    FROM stg_orders
) s
LEFT JOIN rpt_category c ON s.Category = c.CategoryName
GROUP BY s.ProductName, c.CategoryID;


-- Step 4: fill rpt_order
INSERT INTO rpt_order (OrderID, CustomerID, OrderDate)
SELECT DISTINCT
    OrderID,
    CustomerID,
    OrderDate
FROM stg_orders
WHERE OrderID IS NOT NULL;


-- Step 5: fill rpt_order_line
INSERT INTO rpt_order_line (OrderID, ProductID, Quantity)
SELECT
    s.OrderID,
    p.ProductID,
    s.Quantity
FROM stg_orders s
JOIN rpt_product p ON s.ProductName = p.ProductName;


-- ================================================================
-- PART 3: BUSINESS QUERIES
-- ================================================================

-- QUERY 1: Total revenue for the year 2025
SELECT
    COUNT(DISTINCT o.OrderID)                          AS total_orders,
    SUM(ol.Quantity)                                   AS total_units_sold,
    ROUND(SUM(p.UnitPrice * ol.Quantity), 2)           AS total_revenue_2025
FROM rpt_order_line ol
JOIN rpt_order   o ON ol.OrderID   = o.OrderID
JOIN rpt_product p ON ol.ProductID = p.ProductID
WHERE strftime('%Y', o.OrderDate) = '2025';


-- QUERY 2: Top 5 customers by how many items they bought
SELECT
    c.CustomerName,
    c.City,
    COUNT(DISTINCT o.OrderID)                         AS num_orders,
    SUM(ol.Quantity)                                  AS total_items_bought,
    ROUND(SUM(p.UnitPrice * ol.Quantity), 2)          AS total_spent
FROM rpt_customer   c
JOIN rpt_order      o  ON c.CustomerID = o.CustomerID
JOIN rpt_order_line ol ON o.OrderID    = ol.OrderID
JOIN rpt_product    p  ON ol.ProductID = p.ProductID
GROUP BY c.CustomerID, c.CustomerName, c.City
ORDER BY total_items_bought DESC
LIMIT 5;


-- QUERY 3: Compare monthly sales between Q1 (Jan-Mar) and Q4 (Oct-Dec)
SELECT
    strftime('%m', o.OrderDate)  AS month_num,
    CASE
        WHEN strftime('%m', o.OrderDate) IN ('01', '02', '03') THEN 'Q1'
        WHEN strftime('%m', o.OrderDate) IN ('10', '11', '12') THEN 'Q4'
    END                          AS quarter,
    COUNT(DISTINCT o.OrderID)    AS num_orders,
    ROUND(SUM(p.UnitPrice * ol.Quantity), 2) AS monthly_revenue
FROM rpt_order       o
JOIN rpt_order_line  ol ON o.OrderID    = ol.OrderID
JOIN rpt_product     p  ON ol.ProductID = p.ProductID
WHERE strftime('%m', o.OrderDate) IN ('01','02','03','10','11','12')
  AND strftime('%Y', o.OrderDate) = '2025'
GROUP BY strftime('%m', o.OrderDate)
ORDER BY month_num;

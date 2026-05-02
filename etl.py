# ETL Script - Phase 1
# this script reads the raw data files, cleans them up, and loads into database

# what it does:
# 1. reads customers.csv and orders.xlsx
# 2. fixes all the messy data (nulls, duplicates, bad emails/phones, dates)
# 3. puts the clean data into staging tables in our SQLite database

import pandas as pd
import sqlite3
import re


# ============================================================
# STEP 1 - EXTRACT (ust reading both files into dataframes)
# ============================================================

print("reading files...")

df_customers = pd.read_csv("data/customers.csv")
df_orders = pd.read_excel("data/orders.xls")

print("customers rows:", len(df_customers))
print("orders rows:", len(df_orders))
print()

# lets see what the data looks like before cleaning
print("--- customers before cleaning ---")
print(df_customers.head())
print()
print("null values in customers:")
print(df_customers.isnull().sum())
print()

print("--- orders before cleaning ---")
print(df_orders.head())
print()
print("null values in orders:")
print(df_orders.isnull().sum())
print()


# ============================================================
# STEP 2 - TRANSFORM
# ============================================================

print("="*50)
print("CLEANING CUSTOMERS DATA")
print("="*50)

# --- 2.1 remove duplicate rows ---
before = len(df_customers)
df_customers = df_customers.drop_duplicates()
after = len(df_customers)
print(f"duplicates removed: {before - after}")

# reset index after dropping rows
df_customers = df_customers.reset_index(drop=True)


# --- 2.2 fix null values (we are NOT deleting rows, just filling them) ---

# fill missing phone with a placeholder
nullphones = df_customers["Phone"].isnull().sum()
df_customers["Phone"] = df_customers["Phone"].fillna("0000-0000000")
print(f"null phones filled: {nullphones}")

# fill missing city with Unknown
nullcity = df_customers["City"].isnull().sum()
df_customers["City"] = df_customers["City"].fillna("Unknown")
print(f"null cities filled: {nullcity}")

# email nulls will get caught in the validation step below


# --- 2.3 fix date format ---
# dates are in different formats like 2023-01-15, 15/02/2023, 10-04-2023; we want everything as YYYY-MM-DD

def fix_date(d):
    # try all three formats we saw in the data
    if pd.isnull(d):
        return None
    d = str(d).strip()
    # try format 1: 2023-01-15
    try:
        return pd.to_datetime(d, format="%Y-%m-%d").strftime("%Y-%m-%d")
    except:
        pass
    # try format 2: 15/02/2023
    try:
        return pd.to_datetime(d, format="%d/%m/%Y").strftime("%Y-%m-%d")
    except:
        pass
    # try format 3: 10-04-2023
    try:
        return pd.to_datetime(d, format="%d-%m-%Y").strftime("%Y-%m-%d")
    except:
        pass
    # if none worked just return None
    return None

df_customers["JoinDate"] = df_customers["JoinDate"].apply(fix_date)
print("dates standardized to YYYY-MM-DD format")


# --- 2.4 validate email ---
# an email should have @ and a dot after it, like bilal@junaid.com; if its wrong or missing we replace it

def check_email(email):
    if pd.isnull(email):
        return "noemail@placeholder.com"
    email = str(email).strip()
    # basic pattern check
    pattern = r'^[a-zA-Z0-9._+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if re.match(pattern, email):
        return email.lower()
    else:
        return "noemail@placeholder.com"

bad_emails = df_customers["Email"].apply(lambda x: pd.isnull(x) or not re.match(r'^[a-zA-Z0-9._+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', str(x))).sum()
df_customers["Email"] = df_customers["Email"].apply(check_email)
print(f"bad emails fixed: {bad_emails}")


# --- 2.5 validate and clean phone numbers ---
# remove all non-digit characters first then check length

def clean_phone(phone):
    if pd.isnull(phone):
        return "0000-0000000"
    # keep only digits
    digits_only = re.sub(r'\D', '', str(phone))
    # pakistani numbers should be 11 digits starting with 0
    if len(digits_only) < 10:
        return "0000-0000000"
    # format as 03XX-XXXXXXX
    digits_only = digits_only[:11]
    return digits_only[:4] + "-" + digits_only[4:]

df_customers["Phone"] = df_customers["Phone"].apply(clean_phone)
print("phones cleaned and formatted")

print()
print("customers after cleaning:")
print(df_customers)
print()


# now clean the orders

print("="*50)
print("CLEANING ORDERS DATA")
print("="*50)

# remove duplicates
before = len(df_orders)
df_orders = df_orders.drop_duplicates()
after = len(df_orders)
print(f"duplicates removed: {before - after}")
df_orders = df_orders.reset_index(drop=True)

# fill null prices with the average price
null_prices = df_orders["UnitPrice"].isnull().sum()
avg_price = df_orders["UnitPrice"].mean()
df_orders["UnitPrice"] = df_orders["UnitPrice"].fillna(round(avg_price, 2))
print(f"null prices filled with average ({round(avg_price, 2)}): {null_prices} rows")

# fill null quantities with 1
null_qty = df_orders["Quantity"].isnull().sum()
df_orders["Quantity"] = df_orders["Quantity"].fillna(1)
df_orders["Quantity"] = df_orders["Quantity"].astype(int)
print(f"null quantities filled: {null_qty}")

# fix dates in orders too
df_orders["OrderDate"] = df_orders["OrderDate"].apply(fix_date)
print("order dates standardized")

# fill any null customer ids
null_custs = df_orders["CustomerID"].isnull().sum()
df_orders["CustomerID"] = df_orders["CustomerID"].fillna(0).astype(int)
print(f"null customer IDs filled with 0: {null_custs}")

print()
print("orders after cleaning:")
print(df_orders)
print()


# ============================================================
# STEP 3 - LOAD INTO STAGING TABLES (staging = cleaned flat tables, not yet normalized)
# ============================================================

print("="*50)
print("LOADING INTO DATABASE (STAGING LAYER)")
print("="*50)

# connect to sqlite database (creates the file if it doesnt exist)
conn = sqlite3.connect("output/database.db")
cursor = conn.cursor()

# drop old tables if they exist (useful when running the script again)
cursor.execute("DROP TABLE IF EXISTS stg_customers")
cursor.execute("DROP TABLE IF EXISTS stg_orders")
conn.commit()

# create staging tables (these tables mirror the source file columns exactly)
cursor.execute("""
    CREATE TABLE stg_customers (
        CustomerID   INTEGER,
        CustomerName TEXT,
        Phone        TEXT,
        Email        TEXT,
        City         TEXT,
        JoinDate     TEXT
    )
""")

cursor.execute("""
    CREATE TABLE stg_orders (
        OrderID      INTEGER,
        CustomerID   INTEGER,
        ProductName  TEXT,
        Category     TEXT,
        UnitPrice    REAL,
        Quantity     INTEGER,
        OrderDate    TEXT
    )
""")
conn.commit()

# load the cleaned dataframes into the staging tables
df_customers.to_sql("stg_customers", conn, if_exists="append", index=False)
df_orders.to_sql("stg_orders", conn, if_exists="append", index=False)

print("loaded", len(df_customers), "rows into stg_customers")
print("loaded", len(df_orders), "rows into stg_orders")

# verify it worked
cursor.execute("SELECT COUNT(*) FROM stg_customers")
print("stg_customers count:", cursor.fetchone()[0])
cursor.execute("SELECT COUNT(*) FROM stg_orders")
print("stg_orders count:", cursor.fetchone()[0])

conn.close()
print()
print("DONE! database saved to output/database.db")

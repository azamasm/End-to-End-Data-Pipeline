# this file just makes the fake data for our project
# made up customers and orders that look real using a LLM
# the data has mistakes in it on purpose so our ETL has something to clean

# u must have pandas and xlwt installed on ur python workspace; make_data.py was made as one of the students was having problem with excel

import pandas as pd
import xlwt as xl
import random
import datetime

random.seed(42)  # so we get same data every time we run it

# ---- name parts to build pakistani names ----
first_names = [
    "Ahmed", "Sara", "Bilal", "Fatima", "Usman", "Aisha", "Zaid", "Hina",
    "Kamran", "Maria", "Omar", "Nadia", "Tariq", "Sobia", "Asad", "Rabia",
    "Hamza", "Summaya", "Faisal", "Anum", "Ali", "Zara", "Hassan", "Sana",
    "Imran", "Mehwish", "Adnan", "Farah", "Waqas", "Kiran", "Junaid", "Amber",
    "Shahid", "Lubna", "Fahad", "Naila", "Rizwan", "Bushra", "Salman", "Hira",
    "Babar", "Shazia", "Irfan", "Samina", "Kashif", "Rukhsana", "Nasir", "Tahira",
    "Aamir", "Saima", "Zeeshan", "Iram", "Talha", "Maham", "Shoaib", "Nimra",
    "Waheed", "Sidra", "Haroon", "Ayesha", "Sajid", "Maryam", "Ahsan", "Uzma",
    "Shahzad", "Rida", "Farhan", "Asma", "Danish", "Shirin", "Fawad", "Komal",
    "Nabeel", "Sumaira", "Rashid", "Zainab", "Waseem", "Parveen", "Naveed", "Sahar",
]

last_names = [
    "Khan", "Malik", "Hussain", "Noor", "Tariq", "Rehman", "Chaudhry", "Shah",
    "Ali", "Iqbal", "Sheikh", "Aziz", "Mehmood", "Khalid", "Butt", "Farooq",
    "Riaz", "Javed", "Nawaz", "Bashir", "Aslam", "Mirza", "Qureshi", "Siddiqui",
    "Ahmed", "Baig", "Cheema", "Dogar", "Elahi", "Gillani", "Hashmi", "Imtiaz",
    "Jafri", "Karim", "Lodhi", "Mughal", "Niazi", "Paracha", "Raza", "Syed",
    "Tiwana", "Usmani", "Virk", "Warraich", "Yousaf", "Zaidi", "Abbasi", "Bhatti",
    "Choudhry", "Dar", "Gondal", "Haider", "Ismail", "Janjua", "Khokhar",
]

cities = [
    "Lahore", "Karachi", "Islamabad", "Peshawar", "Multan", "Quetta",
    "Faisalabad", "Rawalpindi", "Sialkot", "Gujranwala", "Hyderabad", "Abbottabad",
    "Bahawalpur", "Sargodha", "Sukkur", "Larkana", "Mardan", "Mingora",
    "Rahim Yar Khan", "Sahiwal",
]

email_domains = ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "live.com"]

date_formats = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"]  # three formats mixed on purpose

products = [
    ("Laptop",        "Electronics", 85000.0),
    ("Smartphone",    "Electronics", 45000.0),
    ("Headphones",    "Electronics",  8500.0),
    ("USB Hub",       "Electronics",  2800.0),
    ("Office Chair",  "Furniture",   22000.0),
    ("Study Desk",    "Furniture",   18000.0),
    ("Bookshelf",     "Furniture",   12000.0),
    ("Backpack",      "Accessories",  3500.0),
    ("Water Bottle",  "Accessories",  1200.0),
    ("Sunglasses",    "Accessories",  2200.0),
    ("Notebook Set",  "Stationery",    650.0),
    ("Pen Pack",      "Stationery",    350.0),
    ("Highlighters",  "Stationery",    280.0),
]

join_years  = list(range(2022, 2025))
join_months = list(range(1, 13))
order_months = list(range(1, 13))


# ============================================================
# CUSTOMERS DATA (3000 rows + ~50 duplicates)
# ============================================================

print("generating 3000 customers...")

customers = []

for i in range(1, 3001):
    name = random.choice(first_names) + " " + random.choice(last_names)
    city = random.choice(cities)

    # phone - about 8% will have problems
    phone_roll = random.random()
    if phone_roll < 0.04:
        phone = None                                   # null phone
    elif phone_roll < 0.06:
        phone = str(random.randint(100, 9999))         # too short
    else:
        prefix = random.choice(["0300","0301","0302","0303","0305",
                                 "0309","0310","0311","0312","0313",
                                 "0320","0321","0322","0323","0330",
                                 "0331","0332","0333","0340","0341",
                                 "0344","0345","0346"])
        number = random.randint(1000000, 9999999)
        fmt_roll = random.random()
        if fmt_roll < 0.33:
            phone = f"{prefix}-{number}"
        elif fmt_roll < 0.66:
            phone = f"{prefix} {number}"
        else:
            phone = f"{prefix}{number}"

    # email - about 8% will have problems
    email_roll = random.random()
    first_part = name.split()[0].lower()
    last_part  = name.split()[1].lower()
    if email_roll < 0.03:
        email = None                                              # null
    elif email_roll < 0.06:
        email = f"{first_part}.{last_part}@"                    # missing domain
    elif email_roll < 0.08:
        email = f"{first_part}{last_part}"                      # no @ sign
    else:
        email = f"{first_part}.{last_part}{i}@{random.choice(email_domains)}"

    # city null ~3%
    if random.random() < 0.03:
        city = None

    # join date in mixed formats
    yr  = random.choice(join_years)
    mo  = random.choice(join_months)
    try:
        d = datetime.date(yr, mo, random.randint(1, 28))
        join_date = d.strftime(random.choice(date_formats))
    except:
        join_date = f"{yr}-{mo:02d}-01"

    customers.append([i, name, phone, email, city, join_date])

# add ~50 duplicate rows on purpose
dupes = random.sample(customers[:2950], 50)
customers.extend(dupes)

df_customers = pd.DataFrame(customers, columns=["CustomerID", "CustomerName", "Phone", "Email", "City", "JoinDate"])
df_customers.to_csv("data/customers.csv", index=False)
print("customers.csv created -", len(df_customers), "rows (including ~50 duplicates)")


# ============================================================
# ORDERS DATA (3000+ rows, saved as .xls)
# ============================================================

print("generating 3000+ orders...")

orders = []
order_id = 1001

while len(orders) < 3000:
    cust_id = random.randint(1, 3000)

    # each order has 1-3 products
    num_products = random.randint(1, 3)
    selected_products = random.sample(products, num_products)

    # order date in 2025, mixed formats
    mo = random.choice(order_months)
    try:
        d = datetime.date(2025, mo, random.randint(1, 28))
        order_date = d.strftime(random.choice(date_formats))
    except:
        order_date = f"2025-{mo:02d}-01"

    for (prod_name, category, price) in selected_products:
        qty = random.randint(1, 5)
        # ~6% chance price is null
        price_val = None if random.random() < 0.06 else price
        orders.append([order_id, cust_id, prod_name, category, price_val, qty, order_date])

    order_id += 1

# add ~60 duplicate rows on purpose
dupes2 = random.sample(orders[:2900], 60)
orders.extend(dupes2)

df_orders = pd.DataFrame(orders, columns=["OrderID", "CustomerID", "ProductName", "Category", "UnitPrice", "Quantity", "OrderDate"])
df_orders.to_excel("data/orders.xls", index=False)
print("orders.xls created -", len(df_orders), "rows (including ~60 duplicates)")
print()
print("done! now run etl.py")

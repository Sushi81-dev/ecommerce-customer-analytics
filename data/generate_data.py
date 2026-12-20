"""
Builds the dataset for this project: three years (2023-2025) of orders for a
mid-size Indian online fashion and lifestyle store.

The data is simulated, but every part of it follows patterns seen in real
Indian e-commerce:

- Festive season: demand rises through October and peaks in Diwali week;
  end-of-season sales in late June-July and late December-January.
- Payments: UPI is the largest method and keeps growing; cash on delivery
  (COD) is more common in Tier 2/3 cities.
- Returns: apparel and footwear are returned most; COD orders are refused at
  the door (RTO) far more often than prepaid orders.
- Customers: most buy once; a small loyal group buys again and again.
- Products: a few best-sellers drive most of the revenue.
- Real-world data issues: some missing values and a few duplicate order rows,
  which the notebook cleans.

Run:  python data/generate_data.py
Output: data/raw/*.csv and data/ecommerce.db (SQLite)
"""

from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd

SEED = 2024
rng = np.random.default_rng(SEED)

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
RAW.mkdir(exist_ok=True)

START, END = pd.Timestamp("2023-01-01"), pd.Timestamp("2025-12-31")
DAYS = pd.date_range(START, END, freq="D")

# --------------------------------------------------------------------------
# Calendar: how busy each day is
# --------------------------------------------------------------------------
DIWALI = {2023: "2023-11-12", 2024: "2024-11-01", 2025: "2025-10-20"}
EOSS = [("2023-06-24", "2023-07-16"), ("2023-12-22", "2024-01-07"),
        ("2024-06-22", "2024-07-14"), ("2024-12-20", "2025-01-05"),
        ("2025-06-21", "2025-07-13"), ("2025-12-19", "2025-12-31")]


def day_weight(d: pd.Timestamp) -> float:
    w = 1.0
    w *= 1 + 0.55 * (d - START).days / (END - START).days      # business growth
    w *= 1.12 if d.dayofweek >= 5 else 1.0                      # weekends
    w *= 1.10 if d.day <= 5 else 1.0                            # salary days
    w *= {1: 0.92, 2: 0.85, 3: 0.95, 4: 0.97, 5: 1.0, 6: 0.98,
          7: 1.0, 8: 1.05, 9: 1.08, 10: 1.25, 11: 1.20, 12: 1.05}[d.month]
    diwali = pd.Timestamp(DIWALI[d.year])
    gap = (diwali - d).days
    if 0 <= gap <= 24:                                           # festive run-up
        w *= 1.5 + 1.6 * (24 - gap) / 24
    elif -3 <= gap < 0:                                          # just after Diwali
        w *= 0.7
    for s, e in EOSS:
        if pd.Timestamp(s) <= d <= pd.Timestamp(e):
            w *= 1.45
    return w


weights = np.array([day_weight(d) for d in DAYS])


def in_sale(d: pd.Timestamp) -> bool:
    gap = (pd.Timestamp(DIWALI[d.year]) - d).days
    return (0 <= gap <= 24) or any(pd.Timestamp(s) <= d <= pd.Timestamp(e) for s, e in EOSS)


SALE_DAY = {d: in_sale(d) for d in DAYS}

# --------------------------------------------------------------------------
# Products
# --------------------------------------------------------------------------
CATEGORIES = {
    # category: (sub-categories, median price INR, price spread, share of SKUs, return rate)
    "Women's Apparel": (["Kurtas", "Tops", "Dresses", "Sarees", "Jeans"], 1199, 0.45, 0.24, 0.21),
    "Men's Apparel":   (["T-Shirts", "Shirts", "Jeans", "Ethnic Wear", "Trousers"], 999, 0.40, 0.20, 0.17),
    "Footwear":        (["Sneakers", "Sandals", "Formal Shoes", "Flip-Flops"], 1499, 0.45, 0.14, 0.19),
    "Beauty":          (["Skincare", "Makeup", "Haircare", "Fragrance"], 449, 0.55, 0.16, 0.04),
    "Home & Kitchen":  (["Bedsheets", "Cookware", "Storage", "Decor"], 899, 0.55, 0.14, 0.07),
    "Accessories":     (["Watches", "Bags", "Sunglasses", "Jewellery"], 799, 0.60, 0.12, 0.09),
}
BRANDS = ["Aarna", "Kosha", "Urbanloom", "Neel & Co", "Tara Studio", "Vastra", "Ridge",
          "Saanjh", "Bloomwell", "Indigo Lane", "Mitti Home", "Pace", "Kesar", "Nomad"]

SINGULAR = {"Kurtas": "Kurta", "Tops": "Top", "Dresses": "Dress", "Sarees": "Saree", "T-Shirts": "T-Shirt",
            "Shirts": "Shirt", "Sneakers": "Sneakers", "Sandals": "Sandals", "Formal Shoes": "Formal Shoes",
            "Bedsheets": "Bedsheet Set", "Watches": "Watch", "Bags": "Bag", "Sunglasses": "Sunglasses"}

rows = []
pid = 1000
for cat, (subs, med, spread, share, _) in CATEGORIES.items():
    for _ in range(int(220 * share)):
        sub = rng.choice(subs)
        price = med * np.exp(rng.normal(0, spread))
        price = max(149, round(price / 50) * 50 - 1)             # ends in 49 / 99
        brand = str(rng.choice(BRANDS))
        item = SINGULAR.get(sub, sub)
        rows.append({"product_id": f"P{pid}", "product_name": f"{brand} {item} {pid % 97:02d}",
                     "category": cat, "sub_category": sub, "brand": brand, "mrp": int(price),
                     # most of the range exists from the start; new products keep launching
                     "launch_date": START - pd.Timedelta(days=30) if rng.random() < 0.6
                     else START + pd.Timedelta(days=int(rng.integers(0, 900)))})
        pid += 1
products = pd.DataFrame(rows)
# a few best-sellers: Zipf-like popularity
popularity = 1 / np.arange(1, len(products) + 1) ** 0.85
rng.shuffle(popularity)
products["_pop"] = popularity
RETURN_RATE = {c: v[4] for c, v in CATEGORIES.items()}

# --------------------------------------------------------------------------
# Customers
# --------------------------------------------------------------------------
CITIES = {
    "Tier 1": (["Mumbai", "Delhi", "Bengaluru", "Hyderabad", "Chennai", "Kolkata", "Pune", "Ahmedabad"], 0.52),
    "Tier 2": (["Jaipur", "Lucknow", "Indore", "Kochi", "Chandigarh", "Coimbatore", "Nagpur",
                "Bhubaneswar", "Surat", "Vadodara", "Bhopal", "Visakhapatnam"], 0.31),
    "Tier 3": (["Siliguri", "Guwahati", "Dehradun", "Mysuru", "Udaipur", "Ranchi", "Madurai",
                "Jalandhar", "Durgapur", "Hubballi", "Agra", "Kota"], 0.17),
}
CHANNELS = {  # share of new customers, repeat-tendency multiplier
    "Organic Search": (0.24, 1.15), "Paid Social": (0.27, 0.75), "Google Ads": (0.18, 0.90),
    "Referral": (0.09, 1.40), "Influencer": (0.10, 0.80), "Direct / App": (0.12, 1.30),
}

N_CUSTOMERS = 16000
signup_days = rng.choice(DAYS, size=N_CUSTOMERS, p=weights / weights.sum())
tiers = rng.choice(list(CITIES), size=N_CUSTOMERS, p=[v[1] for v in CITIES.values()])
cities = [rng.choice(CITIES[t][0]) for t in tiers]
channels = rng.choice(list(CHANNELS), size=N_CUSTOMERS, p=[v[0] for v in CHANNELS.values()])
genders = rng.choice(["F", "M", "Other"], size=N_CUSTOMERS, p=[0.61, 0.38, 0.01])
ages = rng.choice(["18-24", "25-34", "35-44", "45-54", "55+"], size=N_CUSTOMERS, p=[0.24, 0.43, 0.21, 0.09, 0.03])

customers = pd.DataFrame({
    "customer_id": [f"C{100000 + i}" for i in range(N_CUSTOMERS)],
    "signup_date": pd.to_datetime(signup_days),
    "city": cities, "city_tier": tiers, "acquisition_channel": channels,
    "gender": genders, "age_band": ages,
}).sort_values("signup_date").reset_index(drop=True)
customers["customer_id"] = [f"C{100000 + i}" for i in range(N_CUSTOMERS)]

# --------------------------------------------------------------------------
# Orders: every customer buys once at sign-up; some come back
# --------------------------------------------------------------------------
day_index = {d: i for i, d in enumerate(DAYS)}
orders, items = [], []
oid = 5_000_000

for c in customers.itertuples(index=False):
    loyalty = rng.gamma(0.6, 1.0) * CHANNELS[c.acquisition_channel][1]   # most low, a few high
    p_return = min(0.85, 0.18 + 0.28 * loyalty)                           # chance of buying again
    d = c.signup_date
    n = 0
    while d <= END:
        n += 1
        tier = c.city_tier
        upi = 0.40 + 0.06 * (d.year - 2023)
        cod = {"Tier 1": 0.14, "Tier 2": 0.24, "Tier 3": 0.34}[tier] - 0.03 * (d.year - 2023)
        pay = rng.choice(["UPI", "Credit/Debit Card", "COD", "Net Banking", "Wallet", "BNPL"],
                         p=np.array([upi, 0.22, cod, 0.05, 0.05, 0.03]) / (upi + 0.35 + cod))
        sale = SALE_DAY[d]
        k = 1 + rng.poisson(0.55 + (0.35 if sale else 0))
        live = products[products["launch_date"] <= d]
        picks = live.sample(n=min(k, len(live)), weights=live["_pop"], random_state=int(rng.integers(1e9)))
        disc_base = 0.28 if sale else 0.10
        gross = 0.0
        lines = []
        for p in picks.itertuples(index=False):
            qty = 1 if rng.random() < 0.88 else 2
            disc = float(np.clip(rng.normal(disc_base, 0.07), 0, 0.6))
            price = round(p.mrp * (1 - disc))
            lines.append((p.product_id, qty, p.mrp, price, p.category))
            gross += price * qty
        coupon = round(min(0.10 * gross, 300)) if (n == 1 and rng.random() < 0.55) else 0
        shipping = 0 if gross >= 499 else 49
        # order outcome
        if pay == "COD" and rng.random() < 0.17:
            status = "RTO"                                          # refused at delivery
        elif rng.random() < 0.035:
            status = "Cancelled"
        else:
            r = np.mean([RETURN_RATE[l[4]] for l in lines]) * (1.35 if pay == "COD" else 1.0)
            status = "Returned" if rng.random() < r else "Delivered"
        oid += 1
        orders.append({"order_id": f"O{oid}", "customer_id": c.customer_id,
                       "order_date": d + pd.Timedelta(minutes=int(rng.integers(7 * 60, 24 * 60))),
                       "payment_method": pay, "order_status": status, "coupon_discount": coupon,
                       "shipping_fee": shipping, "device": rng.choice(["Android App", "iOS App", "Mobile Web", "Desktop"],
                                                                      p=[0.52, 0.14, 0.24, 0.10])})
        for i, (pid_, qty, mrp, price, _) in enumerate(lines, 1):
            items.append({"order_id": f"O{oid}", "line_no": i, "product_id": pid_, "quantity": qty,
                          "mrp": mrp, "selling_price": price})
        # next purchase?
        if rng.random() > p_return * (0.93 ** (n - 1)):
            break
        gap = int(rng.gamma(1.6, 55 / (0.6 + loyalty)))
        d = d + pd.Timedelta(days=max(3, gap))
        # festive pull-forward: returning buyers cluster in sale windows
        if not SALE_DAY.get(d, True) and rng.random() < 0.25:
            d = d + pd.Timedelta(days=int(rng.integers(0, 20)))

orders = pd.DataFrame(orders)
items = pd.DataFrame(items)
orders = orders[orders["order_date"] <= END + pd.Timedelta(days=1)]
items = items[items["order_id"].isin(orders["order_id"])]

# order IDs run in time order, like a real order system
orders = orders.sort_values("order_date").reset_index(drop=True)
new_id = {old: f"O{5_000_001 + i}" for i, old in enumerate(orders["order_id"])}
orders["order_id"] = orders["order_id"].map(new_id)
items["order_id"] = items["order_id"].map(new_id)
items = items.sort_values(["order_id", "line_no"]).reset_index(drop=True)
customers["signup_date"] = customers["signup_date"].dt.date
products["launch_date"] = pd.to_datetime(products["launch_date"]).dt.date

# --------------------------------------------------------------------------
# Real-world data issues (the notebook cleans these)
# --------------------------------------------------------------------------
miss = rng.choice(len(customers), size=int(0.012 * len(customers)), replace=False)
customers.loc[miss, "city"] = np.nan
customers.loc[rng.choice(len(customers), size=int(0.03 * len(customers)), replace=False), "age_band"] = np.nan
dups = orders.sample(n=37, random_state=SEED)
orders = pd.concat([orders, dups]).sort_values("order_date").reset_index(drop=True)

# --------------------------------------------------------------------------
# Save CSVs and the SQLite database
# --------------------------------------------------------------------------
products = products.drop(columns="_pop")
for name, df in {"customers": customers, "products": products, "orders": orders, "order_items": items}.items():
    df.to_csv(RAW / f"{name}.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")

db = ROOT / "ecommerce.db"
db.unlink(missing_ok=True)
con = sqlite3.connect(db)
con.executescript((ROOT.parent / "sql" / "01_schema.sql").read_text())
for name in ["customers", "products", "orders", "order_items"]:
    pd.read_csv(RAW / f"{name}.csv").to_sql(f"stg_{name}", con, index=False)
con.executescript((ROOT.parent / "sql" / "02_load_and_clean.sql").read_text())
con.close()

print(f"customers {len(customers):,} | products {len(products):,} | "
      f"orders {len(orders):,} (incl. 37 duplicates) | order lines {len(items):,}")
print(f"SQLite database written to {db.relative_to(ROOT.parent)}")

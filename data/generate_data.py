"""
generate_data.py
-----------------
Generates a realistic, messy "E-Commerce Orders" dataset for Task 2
(Pre-Project Data Profiling & Audit).

This is NOT a toy dataset. It is generated at a realistic scale (8,000 rows,
17 columns) and has real-world data-quality problems deliberately (and
*documented*) injected into it, so that the profiling/audit pipeline in
src/ has genuine issues to find rather than a happy-path CSV.

Injected issues (kept in a manifest so we can later check the auditor
actually found them):
  1. Missing values at different rates across several columns (MCAR + MNAR-ish)
  2. Exact duplicate rows
  3. Duplicate primary keys (order_id) with conflicting data
  4. Inconsistent categorical labels (Bangalore/Bengaluru, Bombay/Mumbai, etc.)
  5. Inconsistent payment-method labels (Credit Card / credit_card / CC)
  6. Outliers / impossible values (negative age, age=150, negative quantity,
     absurd unit_price)
  7. Mixed-type / malformed numeric column (quantity stored as text sometimes)
  8. Inconsistent date formats in order_date
  9. Right-skewed total_amount with a few extreme data-entry-error spikes
 10. A "clean-looking but wrong" email column (missing '@', trailing spaces)

Run:  python generate_data.py
Output: customer_orders_raw.csv  (in the same folder), plus
        issue_manifest.json describing exactly what was injected and how much.
"""

import numpy as np
import pandas as pd
import json
import os

RNG_SEED = 42
N_ROWS = 8000

rng = np.random.default_rng(RNG_SEED)

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# 1. Base reference data
# ---------------------------------------------------------------------------
CITIES_CANONICAL = ["Bengaluru", "Mumbai", "Delhi", "Chennai", "Hyderabad",
                     "Pune", "Kolkata", "Ahmedabad", "Jaipur", "Lucknow"]

# Real-world messy variants that ALL refer to the canonical city above
CITY_VARIANTS = {
    "Bengaluru": ["Bengaluru", "Bangalore", "bangalore", "BLR", "Banglore"],
    "Mumbai":    ["Mumbai", "Bombay", "mumbai", "MUMBAI"],
    "Delhi":     ["Delhi", "New Delhi", "delhi", "New  Delhi"],
    "Chennai":   ["Chennai", "Madras", "chennai"],
    "Hyderabad": ["Hyderabad", "hyderabad", "Hyd"],
    "Pune":      ["Pune", "pune", "Poona"],
    "Kolkata":   ["Kolkata", "Calcutta", "kolkata"],
    "Ahmedabad": ["Ahmedabad", "ahmedabad", "Amdavad"],
    "Jaipur":    ["Jaipur", "jaipur"],
    "Lucknow":   ["Lucknow", "lucknow"],
}

STATE_MAP = {
    "Bengaluru": "Karnataka", "Mumbai": "Maharashtra", "Delhi": "Delhi",
    "Chennai": "Tamil Nadu", "Hyderabad": "Telangana", "Pune": "Maharashtra",
    "Kolkata": "West Bengal", "Ahmedabad": "Gujarat", "Jaipur": "Rajasthan",
    "Lucknow": "Uttar Pradesh",
}

PAYMENT_CANONICAL = ["Credit Card", "Debit Card", "UPI", "Net Banking", "Cash on Delivery"]
PAYMENT_VARIANTS = {
    "Credit Card": ["Credit Card", "credit card", "CC", "creditcard"],
    "Debit Card": ["Debit Card", "debit card", "DC"],
    "UPI": ["UPI", "upi", "Upi"],
    "Net Banking": ["Net Banking", "netbanking", "NB", "Net  Banking"],
    "Cash on Delivery": ["Cash on Delivery", "COD", "cod", "Cash On Delivery"],
}

PRODUCT_CATEGORIES = ["Electronics", "Apparel", "Home & Kitchen", "Books",
                      "Beauty", "Sports", "Toys", "Grocery"]
PRODUCTS = {
    "Electronics": ["Wireless Earbuds", "Smartphone Case", "Power Bank", "USB Cable", "Bluetooth Speaker"],
    "Apparel": ["Cotton T-Shirt", "Denim Jeans", "Formal Shirt", "Kurta Set", "Jacket"],
    "Home & Kitchen": ["Non-stick Pan", "Water Bottle", "Storage Box", "LED Lamp", "Cutlery Set"],
    "Books": ["Fiction Novel", "Self-Help Book", "Cookbook", "Children's Book", "Biography"],
    "Beauty": ["Face Wash", "Moisturizer", "Lipstick", "Sunscreen", "Shampoo"],
    "Sports": ["Yoga Mat", "Cricket Bat", "Football", "Dumbbell Set", "Skipping Rope"],
    "Toys": ["Building Blocks", "Remote Car", "Puzzle Set", "Soft Toy", "Board Game"],
    "Grocery": ["Basmati Rice 5kg", "Cooking Oil 1L", "Tea Powder 250g", "Atta 5kg", "Spice Combo"],
}
DELIVERY_STATUS = ["Delivered", "In Transit", "Cancelled", "Returned", "Pending"]

FIRST_NAMES = ["Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh",
               "Krishna", "Ishaan", "Rohan", "Ananya", "Diya", "Isha", "Kiara",
               "Myra", "Sara", "Aadhya", "Pari", "Anika", "Riya"]
LAST_NAMES = ["Sharma", "Verma", "Gupta", "Reddy", "Iyer", "Nair", "Patel",
              "Singh", "Rao", "Das", "Kumar", "Menon", "Chatterjee", "Joshi", "Bose"]

# ---------------------------------------------------------------------------
# 2. Generate the clean core, then corrupt it deliberately
# ---------------------------------------------------------------------------
n = N_ROWS
order_ids = np.arange(100000, 100000 + n)

customer_id = rng.integers(20000, 20000 + int(n * 0.55), size=n)  # repeat customers on purpose

first = rng.choice(FIRST_NAMES, size=n)
last = rng.choice(LAST_NAMES, size=n)
customer_name = [f"{f} {l}" for f, l in zip(first, last)]

canonical_city_choice = rng.choice(CITIES_CANONICAL, size=n)
city = []
for c in canonical_city_choice:
    variants = CITY_VARIANTS[c]
    # 55% canonical spelling, 45% spread across messy variants
    weights = [0.55] + [0.45 / (len(variants) - 1)] * (len(variants) - 1)
    city.append(rng.choice(variants, p=weights))
state = [STATE_MAP[c] for c in canonical_city_choice]

email = []
for f, l in zip(first, last):
    domain = rng.choice(["gmail.com", "yahoo.com", "outlook.com", "rediffmail.com"])
    e = f"{f.lower()}.{l.lower()}{rng.integers(1,999)}@{domain}"
    email.append(e)

signup_date = pd.to_datetime("2021-01-01") + pd.to_timedelta(
    rng.integers(0, 1400, size=n), unit="D"
)

order_offset_days = rng.integers(0, 90, size=n)
order_date = signup_date + pd.to_timedelta(order_offset_days, unit="D")

category = rng.choice(PRODUCT_CATEGORIES, size=n)
product_name = [rng.choice(PRODUCTS[c]) for c in category]

quantity = rng.integers(1, 6, size=n).astype(object)

unit_price = np.round(rng.gamma(shape=3.0, scale=250, size=n) + 50, 2)

discount_pct = rng.choice([0, 5, 10, 15, 20, 25], size=n,
                           p=[0.35, 0.2, 0.2, 0.12, 0.08, 0.05])

payment_canon_choice = rng.choice(PAYMENT_CANONICAL, size=n)
payment_method = []
for p in payment_canon_choice:
    variants = PAYMENT_VARIANTS[p]
    weights = [0.6] + [0.4 / (len(variants) - 1)] * (len(variants) - 1)
    payment_method.append(rng.choice(variants, p=weights))

delivery_status = rng.choice(DELIVERY_STATUS, size=n, p=[0.62, 0.15, 0.08, 0.08, 0.07])

customer_age = rng.integers(18, 65, size=n).astype(object)

customer_rating = rng.choice([1, 2, 3, 4, 5], size=n, p=[0.05, 0.07, 0.15, 0.35, 0.38])

df = pd.DataFrame({
    "order_id": order_ids,
    "customer_id": customer_id,
    "customer_name": customer_name,
    "email": email,
    "city": city,
    "state": state,
    "signup_date": signup_date.astype(str),
    "order_date": order_date.astype(str),
    "product_category": category,
    "product_name": product_name,
    "quantity": quantity,
    "unit_price": unit_price,
    "discount_pct": discount_pct,
    "payment_method": payment_method,
    "delivery_status": delivery_status,
    "customer_age": customer_age,
    "customer_rating": customer_rating,
})

# total_amount computed from price/qty/discount, then we'll corrupt a few
def _to_num(q):
    try:
        return float(q)
    except Exception:
        return np.nan

df["total_amount"] = (
    df["unit_price"] * df["quantity"].apply(_to_num) * (1 - df["discount_pct"] / 100)
).round(2)

manifest = {"seed": RNG_SEED, "n_rows_generated": n, "injected_issues": {}}

# ---------------------------------------------------------------------------
# 3. Inject missingness (documented rates)
# ---------------------------------------------------------------------------
def inject_missing(col, frac, note=""):
    idx = rng.choice(df.index, size=int(n * frac), replace=False)
    df.loc[idx, col] = np.nan
    manifest["injected_issues"][f"missing_{col}"] = {
        "column": col, "target_fraction": frac, "n_rows": len(idx), "note": note
    }

inject_missing("email", 0.09, "customers who signed up via guest checkout")
inject_missing("customer_age", 0.16, "age optional at signup, added later via profile update")
inject_missing("discount_pct", 0.18, "discount only logged for promo-code orders")
inject_missing("delivery_status", 0.05, "status not yet synced from courier API")
inject_missing("product_category", 0.02, "legacy orders missing category tag")
inject_missing("customer_rating", 0.30, "rating only submitted for delivered orders")

# ---------------------------------------------------------------------------
# 4. Inject duplicates
# ---------------------------------------------------------------------------
n_exact_dupe = int(n * 0.02)
dupe_rows = df.sample(n=n_exact_dupe, random_state=1).copy()
manifest["injected_issues"]["exact_duplicate_rows"] = {"n_rows": n_exact_dupe,
    "note": "double-submitted form / retry on network failure"}

n_pk_conflict = int(n * 0.01)
conflict_rows = df.sample(n=n_pk_conflict, random_state=2).copy()
conflict_rows["order_id"] = rng.choice(df["order_id"], size=n_pk_conflict, replace=False)
conflict_rows["total_amount"] = np.round(conflict_rows["total_amount"] * 1.15, 2)
manifest["injected_issues"]["duplicate_primary_key_conflicting_data"] = {
    "n_rows": n_pk_conflict, "note": "same order_id reused with different total_amount -> PK not unique"}

df = pd.concat([df, dupe_rows, conflict_rows], ignore_index=True)

# ---------------------------------------------------------------------------
# 5. Inject outliers / impossible values
# ---------------------------------------------------------------------------
idx_age_impossible = rng.choice(df.index, size=int(n * 0.006), replace=False)
df.loc[idx_age_impossible, "customer_age"] = rng.choice([150, 200, -5, 0, 999], size=len(idx_age_impossible))
manifest["injected_issues"]["impossible_customer_age"] = {"n_rows": len(idx_age_impossible),
    "note": "ages like 150, -5, 999 -> sensor/manual-entry errors"}

idx_qty_negative = rng.choice(df.index, size=int(n * 0.004), replace=False)
df.loc[idx_qty_negative, "quantity"] = -1
manifest["injected_issues"]["negative_quantity"] = {"n_rows": len(idx_qty_negative),
    "note": "return/refund rows incorrectly left negative in source system"}

idx_qty_text = rng.choice(df.index, size=int(n * 0.003), replace=False)
df.loc[idx_qty_text, "quantity"] = rng.choice(["two", "N/A", "five", ""], size=len(idx_qty_text))
manifest["injected_issues"]["non_numeric_quantity"] = {"n_rows": len(idx_qty_text),
    "note": "manual order entry typed quantity as text"}

idx_price_spike = rng.choice(df.index, size=int(n * 0.003), replace=False)
df.loc[idx_price_spike, "unit_price"] = rng.choice([99999, 150000, 87650.5], size=len(idx_price_spike))
manifest["injected_issues"]["unit_price_spikes"] = {"n_rows": len(idx_price_spike),
    "note": "decimal-point / currency-unit entry error (e.g. paise entered as rupees)"}

idx_total_spike = rng.choice(df.index, size=int(n * 0.002), replace=False)
df.loc[idx_total_spike, "total_amount"] = rng.choice([999999, 500000.0], size=len(idx_total_spike))
manifest["injected_issues"]["total_amount_spikes"] = {"n_rows": len(idx_total_spike),
    "note": "total_amount not recalculated after manual price override"}

# ---------------------------------------------------------------------------
# 6. Malformed email + inconsistent date formats
# ---------------------------------------------------------------------------
idx_bad_email = rng.choice(df.dropna(subset=["email"]).index, size=int(n * 0.02), replace=False)
df.loc[idx_bad_email, "email"] = df.loc[idx_bad_email, "email"].str.replace("@", "_at_", regex=False) + "  "
manifest["injected_issues"]["malformed_email"] = {"n_rows": len(idx_bad_email),
    "note": "missing '@' symbol / trailing whitespace from CSV export bug"}

idx_alt_date = rng.choice(df.index, size=int(n * 0.06), replace=False)
alt_dates = pd.to_datetime(df.loc[idx_alt_date, "order_date"]).dt.strftime("%d/%m/%Y")
df.loc[idx_alt_date, "order_date"] = alt_dates
manifest["injected_issues"]["inconsistent_date_format"] = {"n_rows": len(idx_alt_date),
    "note": "order_date mixes ISO (YYYY-MM-DD) and DD/MM/YYYY formats -> likely two source systems"}

# ---------------------------------------------------------------------------
# 7. Shuffle rows so injected issues aren't clustered at the end (more realistic)
# ---------------------------------------------------------------------------
df = df.sample(frac=1.0, random_state=7).reset_index(drop=True)

manifest["final_row_count"] = len(df)
manifest["final_column_count"] = df.shape[1]

out_csv = os.path.join(OUT_DIR, "customer_orders_raw.csv")
out_manifest = os.path.join(OUT_DIR, "issue_manifest.json")

df.to_csv(out_csv, index=False)
with open(out_manifest, "w") as f:
    json.dump(manifest, f, indent=2)

print(f"Wrote {len(df)} rows x {df.shape[1]} cols -> {out_csv}")
print(f"Wrote issue manifest -> {out_manifest}")

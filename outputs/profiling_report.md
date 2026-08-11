# Data Profiling Report — customer_orders_raw.csv
_Generated 2026-08-11 09:29_

## 1. Overview & Types (`df.info()` / `df.describe()`)
- **Rows:** 8,240  |  **Columns:** 18

**Column dtypes:**

| Column | dtype |
|---|---|
| order_id | int64 |
| customer_id | int64 |
| customer_name | str |
| email | str |
| city | str |
| state | str |
| signup_date | str |
| order_date | str |
| product_category | str |
| product_name | str |
| quantity | str |
| unit_price | float64 |
| discount_pct | float64 |
| payment_method | str |
| delivery_status | str |
| customer_age | float64 |
| customer_rating | float64 |
| total_amount | float64 |

**`df.info()` output:**
```
<class 'pandas.DataFrame'>
RangeIndex: 8240 entries, 0 to 8239
Data columns (total 18 columns):
 #   Column            Non-Null Count  Dtype  
---  ------            --------------  -----  
 0   order_id          8240 non-null   int64  
 1   customer_id       8240 non-null   int64  
 2   customer_name     8240 non-null   str    
 3   email             7506 non-null   str    
 4   city              8240 non-null   str    
 5   state             8240 non-null   str    
 6   signup_date       8240 non-null   str    
 7   order_date        8240 non-null   str    
 8   product_category  8076 non-null   str    
 9   product_name      8240 non-null   str    
 10  quantity          8229 non-null   str    
 11  unit_price        8240 non-null   float64
 12  discount_pct      6753 non-null   float64
 13  payment_method    8240 non-null   str    
 14  delivery_status   7824 non-null   str    
 15  customer_age      6934 non-null   float64
 16  customer_rating   5766 non-null   float64
 17  total_amount      8240 non-null   float64
dtypes: float64(5), int64(2), str(11)
memory usage: 1.1 MB
```


**`df.describe(include='all')` (transposed, key columns):**

|                  |   count |   unique | top                     |   freq |         mean |         std |       min |        25% |        50% |       75% |    max |
|:-----------------|--------:|---------:|:------------------------|-------:|-------------:|------------:|----------:|-----------:|-----------:|----------:|-------:|
| order_id         |    8240 |      nan | nan                     |    nan | 103993       |  2305       | 100000    | 102000     | 103986     | 105988    | 107999 |
| customer_id      |    8240 |      nan | nan                     |    nan |  22179.8     |  1269.09    |  20000    |  21079.8   |  22171.5   |  23285    |  24398 |
| customer_name    |    8240 |      300 | Ishaan Menon            |     45 |    nan       |   nan       |    nan    |    nan     |    nan     |    nan    |    nan |
| email            |    7506 |     7272 | arjun.menon44@yahoo.com |      3 |    nan       |   nan       |    nan    |    nan     |    nan     |    nan    |    nan |
| city             |    8240 |       32 | Mumbai                  |    481 |    nan       |   nan       |    nan    |    nan     |    nan     |    nan    |    nan |
| state            |    8240 |        9 | Maharashtra             |   1657 |    nan       |   nan       |    nan    |    nan     |    nan     |    nan    |    nan |
| signup_date      |    8240 |     1395 | 2023-03-11              |     14 |    nan       |   nan       |    nan    |    nan     |    nan     |    nan    |    nan |
| order_date       |    8240 |     1861 | 2023-08-01              |     17 |    nan       |   nan       |    nan    |    nan     |    nan     |    nan    |    nan |
| product_category |    8076 |        8 | Sports                  |   1065 |    nan       |   nan       |    nan    |    nan     |    nan     |    nan    |    nan |
| product_name     |    8240 |       40 | Power Bank              |    236 |    nan       |   nan       |    nan    |    nan     |    nan     |    nan    |    nan |
| quantity         |    8229 |        8 | 3                       |   1679 |    nan       |   nan       |    nan    |    nan     |    nan     |    nan    |    nan |
| unit_price       |    8240 |      nan | nan                     |    nan |   1112.58    |  5987.1     |     64.82 |    481.175 |    718.965 |   1032.41 | 150000 |
| discount_pct     |    6753 |      nan | nan                     |    nan |      7.62032 |     7.41518 |      0    |      0     |      5     |     10    |     25 |
| payment_method   |    8240 |       18 | Net Banking             |   1043 |    nan       |   nan       |    nan    |    nan     |    nan     |    nan    |    nan |
| delivery_status  |    7824 |        5 | Delivered               |   4863 |    nan       |   nan       |    nan    |    nan     |    nan     |    nan    |    nan |
| customer_age     |    6934 |      nan | nan                     |    nan |     42.3347  |    35.9594  |     -5    |     29     |     41     |     53    |    999 |
| customer_rating  |    5766 |      nan | nan                     |    nan |      3.96896 |     1.1014  |      1    |      3     |      4     |      5    |      5 |
| total_amount     |    8240 |      nan | nan                     |    nan |   3488.08    | 30598.4     |     93.03 |    954.57  |   1798.81  |   3012.49 | 999999 |

## 2. Missingness
- Overall: **6,592 missing cells** (4.44% of all cells)

| Column | Missing count | Missing % |
|---|---|---|
| customer_rating | 2474 | 30.02% |
| discount_pct | 1487 | 18.05% |
| customer_age | 1306 | 15.85% |
| email | 734 | 8.91% |
| delivery_status | 416 | 5.05% |
| product_category | 164 | 1.99% |
| quantity | 11 | 0.13% |

_Charts:_ `charts/missingness_by_column.png`, `charts/missingness_pattern_heatmap.png`

## 3. Distributions, Skew & Outliers

| Column | Mean | Median | Std | Min | Max | Skew | IQR outliers | % outliers |
|---|---|---|---|---|---|---|---|---|
| order_id | 103993.27 | 103986.50 | 2305.00 | 100000.00 | 107999.00 | 0.01 | 0 | 0.0% |
| customer_id | 22179.76 | 22171.50 | 1269.09 | 20000.00 | 24398.00 | 0.03 | 0 | 0.0% |
| unit_price | 1112.58 | 718.96 | 5987.10 | 64.82 | 150000.00 | 19.79 | 216 | 2.62% |
| discount_pct | 7.62 | 5.00 | 7.42 | 0.00 | 25.00 | 0.72 | 0 | 0.0% |
| customer_age | 42.33 | 41.00 | 35.96 | -5.00 | 999.00 | 21.85 | 26 | 0.37% |
| customer_rating | 3.97 | 4.00 | 1.10 | 1.00 | 5.00 | -1.07 | 0 | 0.0% |
| total_amount | 3488.08 | 1798.81 | 30598.41 | 93.03 | 999999.00 | 26.67 | 282 | 3.42% |
| quantity (coerced from text) | 3.00 | 3.00 | 1.43 | -1.00 | 5.00 | -0.07 | 0 | 0.0% |

_Interpretation:_ Skew > 1 or < -1 indicates a meaningfully asymmetric distribution (right tail for `unit_price` / `total_amount` here — a small number of very high-value orders). IQR outliers are flagged for review, **not** automatically deleted — see the prioritised issues list for the reasoning per column.

_Charts:_ one `charts/distribution_<column>.png` per numeric column (histogram + boxplot side by side).

## 4. Duplicates & Primary-Key Uniqueness
- **Exact duplicate rows:** 121 (242 rows involved in total)
- **Primary key `order_id`:** ❌ NOT UNIQUE — 8000 unique values across 8240 rows.
  - 238 key values repeat, affecting 478 rows. Examples: [103704, 105228, 102567, 101909, 101682]
- **Near-duplicate customers** (same name+email, different casing/whitespace): 1199 rows

_Chart:_ `charts/duplicates_summary.png`

## 5. Inconsistent Categorical Labels

**`city`** — 32 raw unique values
  - Likely same value: ['Ahmedabad', 'Amdavad', 'ahmedabad']
  - Likely same value: ['Bangalore', 'Banglore', 'bangalore']
  - Case/whitespace variants of 'delhi': ['Delhi', 'delhi']
  - Case/whitespace variants of 'chennai': ['Chennai', 'chennai']
  - Case/whitespace variants of 'jaipur': ['Jaipur', 'jaipur']
  - Case/whitespace variants of 'mumbai': ['Mumbai', 'mumbai', 'MUMBAI']
  - Case/whitespace variants of 'ahmedabad': ['Ahmedabad', 'ahmedabad']
  - Case/whitespace variants of 'new delhi': ['New Delhi', 'New  Delhi']
  - Case/whitespace variants of 'lucknow': ['lucknow', 'Lucknow']
  - Case/whitespace variants of 'kolkata': ['Kolkata', 'kolkata']
  - Case/whitespace variants of 'hyderabad': ['hyderabad', 'Hyderabad']
  - Case/whitespace variants of 'pune': ['pune', 'Pune']
  - Case/whitespace variants of 'bangalore': ['bangalore', 'Bangalore']

**`payment_method`** — 18 raw unique values
  - Likely same value: ['Credit Card', 'Debit Card', 'credit card', 'debit card']
  - Likely same value: ['Net  Banking', 'Net Banking', 'netbanking']
  - Likely same value: ['Credit Card', 'credit card', 'creditcard']
  - Case/whitespace variants of 'debit card': ['Debit Card', 'debit card']
  - Case/whitespace variants of 'cod': ['COD', 'cod']
  - Case/whitespace variants of 'credit card': ['Credit Card', 'credit card']
  - Case/whitespace variants of 'net banking': ['Net  Banking', 'Net Banking']
  - Case/whitespace variants of 'cash on delivery': ['Cash On Delivery', 'Cash on Delivery']
  - Case/whitespace variants of 'upi': ['UPI', 'Upi', 'upi']

## 6. Prioritised Data-Quality Issues
See `data_quality_issues.csv` for the full machine-readable list (17 issues found: 5 HIGH, 7 MEDIUM, 5 LOW) and `audit_note.md` for the narrative write-up.

## 7. Pipeline Step Failures
None — all profiling steps completed successfully on this run.
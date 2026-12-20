# E-commerce Customer Analytics

**SQL · Python · Jupyter** — an end-to-end customer analysis for an Indian online fashion and lifestyle store, covering three years of orders (2023–2025).

The project answers three business questions:

1. **Where does revenue come from**, and how much depends on the festive season?
2. **Why don't customers come back** after their first order, and which customers are worth the most?
3. **What is lost after the order is placed**: returns, cash-on-delivery refusals and cancellations?

![Monthly net revenue](reports/figures/01_monthly_revenue.png)

---

## Key findings

| | Finding |
|---|---|
| 📈 | Net revenue grew from **₹0.81 Cr (2023) to ₹1.34 Cr (2025)**, but growth slowed from 44% to 15% a year. |
| 🔁 | Only **about 11% of new customers order again the next month**, and about 70% never order a second time. New customers still drive most of the growth. |
| 🪔 | The **25 days before Diwali bring 12–17% of yearly revenue**, at 1.8–2.7× normal daily revenue, with discounts twice the usual level. |
| 👑 | **Champions and Loyal customers are 6% of buyers but 16% of revenue.** |
| 📦 | **Cash-on-delivery orders are not kept 34% of the time vs 18% for prepaid**, mostly because customers refuse the parcel at the door (RTO). |
| 🎯 | **Referral and direct/app customers are worth ~18% more in their first 180 days** than customers from paid social or influencers. |

### Recommendations

- **Win the second order:** a post-delivery journey for first-time buyers (review request, then a personalised offer 3–4 weeks later).
- **Keep festive buyers:** plan a January follow-up for customers who join in October–November.
- **Cut COD losses:** a small prepaid discount at checkout and confirmation calls for high-value COD orders, starting in Tier 2/3 cities.
- **Rebalance acquisition spend** toward referral and organic channels.
- **Reduce apparel returns** with better size guides on the most-returned products.

<p>
  <img src="reports/figures/03_cohort_retention.png" width="49%" alt="Cohort retention heatmap">
  <img src="reports/figures/05_not_kept_by_payment.png" width="49%" alt="Orders not kept by payment type">
</p>
<p>
  <img src="reports/figures/04_rfm_segments.png" width="49%" alt="RFM segments">
  <img src="reports/figures/06_channel_value.png" width="49%" alt="Value by acquisition channel">
</p>

---

## How it's built

```
raw CSV exports ──► SQLite database ──► SQL analysis queries ──► Python / pandas ──► charts & findings
 (data/raw)          (cleaned, with      (sql/03–08)              (notebook)
                      a revenue view)
```

| Step | What happens | Where |
|---|---|---|
| Data | Raw exports: customers, products, orders, order lines | `data/raw/` |
| Load & clean | Schema, duplicate orders removed, missing values labelled, `v_order_value` view | `sql/01_schema.sql`, `sql/02_load_and_clean.sql` |
| Analysis (SQL) | Monthly KPIs with year-on-year growth, cohort retention, RFM scoring with `NTILE`, returns/RTO by payment and city tier, 180-day value by channel, festive-season lift | `sql/03`–`sql/08` |
| Analysis (Python) | Runs the queries, adds pandas analysis, draws the charts, writes the findings | `notebooks/customer_analytics.ipynb` |
| Automation | GitHub Actions rebuilds the data, runs the notebook and saves the charts whenever the code changes | `.github/workflows/build.yml` |

**SQL techniques used:** CTEs, window functions (`LAG`, `NTILE`, `ROW_NUMBER`), conditional aggregation, date arithmetic, views, de-duplication.

## The data

The dataset is **simulated**, because real customer data can't be shared publicly. It is built to behave like real Indian e-commerce data:

- demand rises through October and peaks before Diwali, with end-of-season sales in summer and winter
- UPI is the main payment method and grows every year; COD is more common in smaller cities
- apparel and footwear are returned most often; COD orders are often refused at the door
- most customers buy once, while a small loyal group buys many times
- a few best-selling products drive most of the sales
- the raw export has real-world problems (duplicate rows, missing values) that the pipeline cleans

| Table | Rows | Description |
|---|---|---|
| `customers` | 16,000 | sign-up date, city and city tier, acquisition channel, gender, age band |
| `products` | 217 | category, sub-category, brand, list price (MRP) |
| `orders` | 24,367 | date, payment method, status (Delivered / Returned / RTO / Cancelled), coupon, shipping fee, device |
| `order_items` | 40,135 | product, quantity, list price, selling price |

## Run it yourself

```bash
git clone https://github.com/Sushi81-dev/ecommerce-customer-analytics.git
cd ecommerce-customer-analytics
pip install -r requirements.txt

python data/generate_data.py          # builds data/raw/*.csv and data/ecommerce.db
cd notebooks && jupyter notebook customer_analytics.ipynb
```

You can also run any query on its own, for example with the `sqlite3` command line: `sqlite3 data/ecommerce.db < sql/07_channel_value.sql`.

## Repository structure

```
├── data/
│   ├── generate_data.py      # builds the dataset and the SQLite database
│   └── raw/                  # raw CSV exports
├── sql/                      # schema, cleaning and analysis queries
├── src/helpers.py            # database access, chart style
├── notebooks/
│   └── customer_analytics.ipynb
├── reports/figures/          # charts used in this README
└── .github/workflows/        # automatic rebuild
```

## Author

**Susmita Mukherjee** · Data & analytics · [GitHub](https://github.com/Sushi81-dev)

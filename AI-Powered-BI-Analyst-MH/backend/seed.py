# backend/seed.py
# Generates a demo sales CSV so you can test without real data.
# Run:  python -m backend.seed

from __future__ import annotations
import random
from datetime import date, timedelta
from pathlib import Path
import pandas as pd

REGIONS   = ["North", "South", "East", "West", "Central"]
PRODUCTS  = ["Laptop Pro", "Wireless Earbuds", "Smart Watch", "Winter Jacket",
             "Running Shoes", "Organic Pack", "Protein Bars", "Python Guide",
             "Yoga Mat", "Dumbbells Set"]
CATEGORIES = {
    "Laptop Pro": "Electronics",  "Wireless Earbuds": "Electronics",
    "Smart Watch": "Electronics", "Winter Jacket": "Clothing",
    "Running Shoes": "Clothing",  "Organic Pack": "Food",
    "Protein Bars": "Food",       "Python Guide": "Books",
    "Yoga Mat": "Sports",         "Dumbbells Set": "Sports",
}
PRICES = {p: round(random.uniform(15, 450), 2) for p in PRODUCTS}


def generate(path: str = "sample_sales_data.csv", years: int = 2) -> None:
    rows = []
    start = date(2024 - years + 1, 1, 1)
    end   = date(2024, 12, 31)
    current = start
    while current <= end:
        for _ in range(random.randint(4, 15)):
            product  = random.choice(PRODUCTS)
            price    = PRICES[product]
            cost     = round(price * random.uniform(0.4, 0.65), 2)
            qty      = random.randint(1, 20)
            discount = random.choice([0, 0, 0, 0.05, 0.1])
            revenue  = round(qty * price * (1 - discount), 2)
            profit   = round(revenue - qty * cost, 2)
            rows.append({
                "date":     current.isoformat(),
                "region":   random.choice(REGIONS),
                "product":  product,
                "category": CATEGORIES[product],
                "quantity": qty,
                "unit_price": price,
                "discount": discount,
                "revenue":  revenue,
                "profit":   profit,
            })
        current += timedelta(days=1)

    df = pd.DataFrame(rows)
    df.to_csv(path, index=False)
    print(f"✅ Generated {len(df):,} rows → {path}")


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "sample_sales_data.csv"
    generate(str(out))

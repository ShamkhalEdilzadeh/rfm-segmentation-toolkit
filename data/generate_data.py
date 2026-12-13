"""
Generate a synthetic transactions dataset for RFM demos.

The data is fully synthetic: no real customers or company data.
It mimics a fintech / e-commerce app with customers of different
behavioural profiles (loyal, regular, occasional, churning, new).

Usage:
    python data/generate_data.py
Output:
    data/transactions.csv  (customer_id, transaction_date, amount)
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_CUSTOMERS = 5000
END_DATE = pd.Timestamp("2026-11-30")
START_DATE = END_DATE - pd.DateOffset(months=12)

# profile: (share of customers, avg transactions/year, avg amount, last-activity window in days)
PROFILES = {
    "loyal":      (0.12, 60, 45, (0, 15)),
    "regular":    (0.25, 24, 30, (0, 45)),
    "occasional": (0.28, 6, 25, (0, 120)),
    "churning":   (0.20, 10, 30, (120, 300)),
    "new":        (0.15, 3, 20, (0, 40)),
}


def generate(n_customers: int = N_CUSTOMERS, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    names = list(PROFILES)
    shares = np.array([PROFILES[p][0] for p in names])
    profiles = rng.choice(names, size=n_customers, p=shares / shares.sum())

    total_days = (END_DATE - START_DATE).days
    rows = []
    for i, profile in enumerate(profiles, start=1):
        _, freq, avg_amt, (rmin, rmax) = PROFILES[profile]
        n_tx = max(1, rng.poisson(freq))
        last_day = total_days - rng.integers(rmin, rmax + 1)  # days from START_DATE
        first_day = 0 if profile != "new" else max(0, last_day - 60)
        days = rng.integers(first_day, last_day + 1, size=n_tx)
        days[0] = last_day  # guarantee the last activity date
        amounts = rng.gamma(shape=2.0, scale=avg_amt / 2.0, size=n_tx).round(2) + 1
        cid = f"C{i:05d}"
        for d, a in zip(days, amounts):
            rows.append((cid, START_DATE + pd.Timedelta(days=int(d)), float(a)))

    df = pd.DataFrame(rows, columns=["customer_id", "transaction_date", "amount"])
    return df.sort_values(["transaction_date", "customer_id"]).reset_index(drop=True)


if __name__ == "__main__":
    out = Path(__file__).parent / "transactions.csv"
    df = generate()
    df.to_csv(out, index=False, date_format="%Y-%m-%d")
    print(f"Saved {len(df):,} transactions for {df.customer_id.nunique():,} customers -> {out}")

"""
RFM segmentation toolkit.

Scores every customer on Recency, Frequency and Monetary value (1-5 quintiles)
and maps the scores to 10 actionable CVM segments.

Usage:
    python rfm.py                                   # uses data/transactions.csv
    python rfm.py --input my_data.csv --snapshot 2026-12-01

Input CSV columns: customer_id, transaction_date, amount
Outputs (in ./output):
    rfm_customers.csv    one row per customer with R, F, M scores and segment
    segment_summary.csv  size, share and averages per segment
    rfm_segments.png     segment size & revenue share chart
"""
import argparse
from pathlib import Path

import pandas as pd

# (segment, rule) evaluated top to bottom on R score and FM score (avg of F and M)
SEGMENT_RULES = [
    ("Champions",           lambda r, fm: (r >= 4) & (fm >= 4.5)),
    ("Loyal Customers",     lambda r, fm: (r >= 3) & (fm >= 3.5)),
    ("Potential Loyalists", lambda r, fm: (r >= 4) & (fm >= 2)),
    ("New Customers",       lambda r, fm: (r >= 4) & (fm < 2)),
    ("Need Attention",      lambda r, fm: (r == 3) & (fm >= 2.5)),
    ("Promising",           lambda r, fm: (r == 3) & (fm < 2.5)),
    ("Can't Lose Them",     lambda r, fm: (r <= 2) & (fm >= 4.5)),
    ("At Risk",             lambda r, fm: (r <= 2) & (fm >= 3)),
    ("About to Sleep",      lambda r, fm: (r == 2) & (fm < 3)),
    ("Hibernating",         lambda r, fm: (r == 1) & (fm < 3)),
]

SEGMENT_ORDER = [name for name, _ in SEGMENT_RULES]


def score(series: pd.Series, ascending: bool = True) -> pd.Series:
    """Quintile score 1-5. Ranking first avoids duplicate bin edges."""
    ranked = series.rank(method="first", ascending=ascending)
    return pd.qcut(ranked, 5, labels=[1, 2, 3, 4, 5]).astype(int)


def compute_rfm(tx: pd.DataFrame, snapshot: pd.Timestamp | None = None) -> pd.DataFrame:
    tx = tx.copy()
    tx["transaction_date"] = pd.to_datetime(tx["transaction_date"])
    if snapshot is None:
        snapshot = tx["transaction_date"].max() + pd.Timedelta(days=1)

    rfm = tx.groupby("customer_id").agg(
        last_tx=("transaction_date", "max"),
        frequency=("transaction_date", "count"),
        monetary=("amount", "sum"),
    )
    rfm["recency"] = (snapshot - rfm["last_tx"]).dt.days
    rfm["monetary"] = rfm["monetary"].round(2)

    rfm["R"] = score(rfm["recency"], ascending=False)  # fewer days = higher score
    rfm["F"] = score(rfm["frequency"])
    rfm["M"] = score(rfm["monetary"])
    rfm["RFM_code"] = rfm["R"].astype(str) + rfm["F"].astype(str) + rfm["M"].astype(str)

    fm = (rfm["F"] + rfm["M"]) / 2
    rfm["segment"] = "Other"
    assigned = pd.Series(False, index=rfm.index)
    for name, rule in SEGMENT_RULES:
        mask = rule(rfm["R"], fm) & ~assigned
        rfm.loc[mask, "segment"] = name
        assigned |= mask

    return rfm.drop(columns="last_tx").reset_index()[
        ["customer_id", "recency", "frequency", "monetary", "R", "F", "M", "RFM_code", "segment"]
    ]


def summarize(rfm: pd.DataFrame) -> pd.DataFrame:
    s = rfm.groupby("segment").agg(
        customers=("customer_id", "count"),
        avg_recency_days=("recency", "mean"),
        avg_frequency=("frequency", "mean"),
        avg_monetary=("monetary", "mean"),
        revenue=("monetary", "sum"),
    )
    s["customer_share_%"] = 100 * s["customers"] / s["customers"].sum()
    s["revenue_share_%"] = 100 * s["revenue"] / s["revenue"].sum()
    order = [x for x in SEGMENT_ORDER + ["Other"] if x in s.index]
    return s.loc[order].round(1).reset_index()


def plot(summary: pd.DataFrame, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    df = summary.iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 6))
    y = range(len(df))
    ax.barh([i + 0.2 for i in y], df["customer_share_%"], height=0.4, label="Customers %", color="#4C78A8")
    ax.barh([i - 0.2 for i in y], df["revenue_share_%"], height=0.4, label="Revenue %", color="#F58518")
    ax.set_yticks(list(y))
    ax.set_yticklabels(df["segment"])
    ax.set_xlabel("% of total")
    ax.set_title("RFM segments: share of customers vs. share of revenue")
    ax.legend(loc="lower right", frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    here = Path(__file__).parent
    p = argparse.ArgumentParser(description="RFM segmentation")
    p.add_argument("--input", default=here / "data" / "transactions.csv")
    p.add_argument("--snapshot", default=None, help="Analysis date, YYYY-MM-DD (default: day after last transaction)")
    p.add_argument("--outdir", default=here / "output")
    args = p.parse_args()

    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    tx = pd.read_csv(args.input)
    snapshot = pd.Timestamp(args.snapshot) if args.snapshot else None

    rfm = compute_rfm(tx, snapshot)
    summary = summarize(rfm)

    rfm.to_csv(out / "rfm_customers.csv", index=False)
    summary.to_csv(out / "segment_summary.csv", index=False)
    plot(summary, out / "rfm_segments.png")

    print(summary.to_string(index=False))
    print(f"\nSaved results to {out.resolve()}")


if __name__ == "__main__":
    main()

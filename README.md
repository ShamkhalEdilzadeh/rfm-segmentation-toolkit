# RFM Segmentation Toolkit

Turn raw transactions into **10 actionable customer segments** and a **CVM action plan** in one command.

Built by a CVM practitioner with 6+ years in fintech, e-commerce and telecom loyalty programs. The focus is not only *who* the customers are, but *what to do* with each segment.

![RFM segments](output/rfm_segments.png)

---

## What is RFM?
| Metric | Question | Score 5 means |
|---|---|---|
| **R**ecency | How recently did the customer transact? | Very recent |
| **F**requency | How often do they transact? | Very often |
| **M**onetary | How much do they spend? | Top spenders |

Each metric is scored **1–5 by quintiles**. Segments are assigned from the **R score** and the **FM score** (average of F and M).

## Quick start
```bash
pip install -r requirements.txt
python data/generate_data.py      # optional: regenerate the synthetic dataset
python rfm.py                     # run segmentation on data/transactions.csv
```
Use your own data:
```bash
python rfm.py --input my_transactions.csv --snapshot 2026-12-01
```
Input CSV needs 3 columns: `customer_id`, `transaction_date`, `amount`.

Prefer SQL? [`sql/rfm.sql`](sql/rfm.sql) has the same logic with `NTILE(5)` and runs directly in your data warehouse.

## Output
| File | Content |
|---|---|
| `output/rfm_customers.csv` | One row per customer: recency, frequency, monetary, R/F/M scores, RFM code, segment |
| `output/segment_summary.csv` | Size, share and averages per segment |
| `output/rfm_segments.png` | Customer share vs. revenue share chart |

## Results on the sample dataset
5,000 synthetic customers, 87K transactions, 12 months.

| Segment | Customers % | Revenue % | Avg recency (days) | Avg transactions |
|---|---:|---:|---:|---:|
| Champions | 17.5 | **60.1** | 10 | 50.0 |
| Loyal Customers | 17.8 | 19.5 | 24 | 22.8 |
| At Risk | 18.2 | **10.4** | 176 | 11.9 |
| About to Sleep | 15.0 | 3.1 | 81 | 5.2 |
| New Customers | 8.9 | 0.8 | 13 | 2.9 |
| Promising | 8.7 | 1.1 | 33 | 3.6 |
| Hibernating | 6.1 | 1.7 | 205 | 6.3 |
| Potential Loyalists | 5.7 | 1.7 | 13 | 7.2 |
| Need Attention | 1.5 | 0.6 | 34 | 8.8 |
| Can't Lose Them | 0.8 | 1.1 | 45 | 28.3 |

**Key insight:** 35% of customers (Champions + Loyal) generate ~80% of revenue, while **At Risk** customers hold 10% of revenue that is slipping away. That is the first retention target.

## From segments to actions: CVM playbook
| Segment | Goal | Recommended actions | Channel |
|---|---|---|---|
| **Champions** | Retain & advocate | VIP tier, early access, referral program, no discounts needed | App push, personal manager |
| **Loyal Customers** | Upsell | Cross-sell new products, tier upgrade challenges, bonus multipliers | Push, in-app |
| **Potential Loyalists** | Build habit | Frequency-based cashback ("5 transactions = bonus"), onboarding to 2nd product | Trigger push |
| **New Customers** | Activate | Welcome journey, first-week incentives, product education | Trigger: day 1/3/7 |
| **Promising** | Increase engagement | Personalized offers based on first purchases, limited-time bonus | Push, SMS |
| **Need Attention** | Re-engage | Personalized recommendations, "we miss you" bonus, short survey | Push, email |
| **Can't Lose Them** | Win back fast | Personal outreach, strong exclusive offer, ask for feedback | Call center, personal SMS |
| **At Risk** | Prevent churn | Win-back campaign with time-limited cashback, reminder of unused bonuses | Trigger + bulk |
| **About to Sleep** | Reactivate | Low-cost reactivation offer, content about new features | Bulk push / SMS |
| **Hibernating** | Reactivate or deprioritize | One low-cost win-back attempt, then exclude from paid channels | Bulk, low frequency |

**Measure every action with a control group:** split each target segment into treatment and holdout, and report incremental uplift, not raw conversion.

## Project structure
```
rfm-segmentation-toolkit/
├── data/
│   ├── generate_data.py     # synthetic data generator
│   └── transactions.csv     # sample dataset (synthetic)
├── sql/
│   └── rfm.sql              # SQL version (PostgreSQL)
├── output/                  # results
├── rfm.py                   # main script
└── requirements.txt
```

## Notes
- The dataset is **100% synthetic**. No real customer or company data is used.
- Quintile scoring adapts to any business. Review segment rules in `SEGMENT_RULES` (`rfm.py`) for your context.
- Re-run monthly and track **segment migration** (e.g. Loyal → At Risk) as an early churn signal.

## Author
**Shamkhal Edilzadeh**, Product Marketing & CVM Specialist · [LinkedIn](https://www.linkedin.com/in/shamkhaledilzadeh) · [GitHub](https://github.com/ShamkhalEdilzadeh)

License: MIT

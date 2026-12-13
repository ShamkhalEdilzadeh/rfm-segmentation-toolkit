-- RFM segmentation in SQL (PostgreSQL syntax; works with small changes in
-- Oracle, SQL Server, BigQuery, Snowflake).
-- Same logic as rfm.py: quintile scores 1-5 and 10 CVM segments.
--
-- Expected table: transactions(customer_id, transaction_date, amount)
-- Snapshot date = day after the last transaction (change it to your report date).

WITH params AS (
    SELECT MAX(transaction_date) + INTERVAL '1 day' AS snapshot_date
    FROM transactions
),

base AS (
    SELECT
        t.customer_id,
        DATE_PART('day', p.snapshot_date - MAX(t.transaction_date)) AS recency,
        COUNT(*)                                                    AS frequency,
        ROUND(SUM(t.amount)::numeric, 2)                            AS monetary
    FROM transactions t
    CROSS JOIN params p
    GROUP BY t.customer_id, p.snapshot_date
),

scored AS (
    SELECT
        b.*,
        NTILE(5) OVER (ORDER BY recency DESC, customer_id)   AS r,  -- most recent = 5
        NTILE(5) OVER (ORDER BY frequency ASC, customer_id)  AS f,
        NTILE(5) OVER (ORDER BY monetary ASC, customer_id)   AS m
    FROM base b
),

segmented AS (
    SELECT
        s.*,
        CONCAT(r, f, m)    AS rfm_code,
        (f + m) / 2.0      AS fm,
        CASE
            WHEN r >= 4 AND (f + m) / 2.0 >= 4.5 THEN 'Champions'
            WHEN r >= 3 AND (f + m) / 2.0 >= 3.5 THEN 'Loyal Customers'
            WHEN r >= 4 AND (f + m) / 2.0 >= 2   THEN 'Potential Loyalists'
            WHEN r >= 4                          THEN 'New Customers'
            WHEN r = 3  AND (f + m) / 2.0 >= 2.5 THEN 'Need Attention'
            WHEN r = 3                           THEN 'Promising'
            WHEN r <= 2 AND (f + m) / 2.0 >= 4.5 THEN 'Can''t Lose Them'
            WHEN r <= 2 AND (f + m) / 2.0 >= 3   THEN 'At Risk'
            WHEN r = 2                           THEN 'About to Sleep'
            ELSE                                      'Hibernating'
        END AS segment
    FROM scored s
)

-- 1) Customer-level output
-- SELECT customer_id, recency, frequency, monetary, r, f, m, rfm_code, segment FROM segmented;

-- 2) Segment summary
SELECT
    segment,
    COUNT(*)                                                       AS customers,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)             AS customer_share_pct,
    ROUND(AVG(recency)::numeric, 1)                                AS avg_recency_days,
    ROUND(AVG(frequency)::numeric, 1)                              AS avg_frequency,
    ROUND(AVG(monetary)::numeric, 1)                               AS avg_monetary,
    ROUND(100.0 * SUM(monetary) / SUM(SUM(monetary)) OVER (), 1)   AS revenue_share_pct
FROM segmented
GROUP BY segment
ORDER BY revenue_share_pct DESC;

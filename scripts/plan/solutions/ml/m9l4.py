"""Feature list for a card-fraud model and point-in-time joins

Approach:
Twelve features, grouped (store; freshness; one leakage or skew risk):
Static:
1. Account age in days (offline + online; daily; computing it from today's date in training instead of the transaction date leaks the future).
2. Card type, credit or debit (both; on change; trivial skew if the codes differ between systems).
3. Customer's home country (both; on change; a later address change applied to old rows leaks).
4. Merchant category code (both; daily; mappings that change over time give different values in training and serving).
Batch aggregates:
5. Average spend over 30 days (both; daily; must be computed as of the transaction time, not as of the training run).
6. Number of distinct merchants in 30 days (both; daily; same issue).
7. Chargeback rate of the merchant over 90 days (both; daily; chargebacks arrive weeks late, so recent values are understated in serving but complete in training, a classic skew).
8. Customer's typical transaction hour (both; daily; time zones must match in both paths).
Real-time:
9. Transactions in the last 10 minutes (online, logged for offline; seconds; serving counts may miss in-flight events that the batch log includes).
10. Amount divided by the customer's average amount (online; seconds; the average must exclude the current transaction).
11. Distance from the previous transaction's location (online; seconds; missing GPS handled as 0 in one path and null in the other).
12. New device or IP for this account (online; seconds; the "first seen" table must only include events before this one).

Building a training set with point-in-time joins: for every labelled transaction at time t, join each feature's value as it was known at t (the latest snapshot at or before t), never a later one. The script shows this with `pandas.merge_asof` and compares it with a naive join on the latest value, which leaks: the naive join gives the model feature values computed after the transaction, so offline metrics look better than anything serving can reproduce.

Expected output:
point-in-time join (correct):
card_id                  ts  amount  avg_spend_30d  is_fraud
      A 2026-01-05 10:00:00    1200           1000         0
      A 2026-01-12 09:00:00     800           1100         0
      A 2026-01-20 18:00:00   15000           1100         1
      B 2026-01-07 12:00:00     300            250         0
      B 2026-01-25 08:00:00    9000           4650         1

naive join on latest snapshot (leaks the future):
card_id                  ts  amount  avg_spend_30d  is_fraud
      A 2026-01-05 10:00:00    1200           5700         0
      A 2026-01-12 09:00:00     800           5700         0
      A 2026-01-20 18:00:00   15000           5700         1
      B 2026-01-07 12:00:00     300           4650         0
      B 2026-01-25 08:00:00    9000           4650         1
"""
import pandas as pd

transactions = pd.DataFrame({
    "card_id": ["A", "A", "A", "B", "B"],
    "ts": pd.to_datetime(["2026-01-05 10:00", "2026-01-12 09:00", "2026-01-20 18:00", "2026-01-07 12:00", "2026-01-25 08:00"]),
    "amount": [1200, 800, 15000, 300, 9000],
    "is_fraud": [0, 0, 1, 0, 1],
})
# Daily snapshots of a batch feature: 30-day average spend, as computed at each snapshot time.
snapshots = pd.DataFrame({
    "card_id": ["A", "A", "A", "B", "B"],
    "ts": pd.to_datetime(["2026-01-01", "2026-01-10", "2026-01-21", "2026-01-01", "2026-01-24"]),
    "avg_spend_30d": [1000, 1100, 5700, 250, 4650],
})

point_in_time = pd.merge_asof(transactions.sort_values("ts"), snapshots.sort_values("ts"),
                              on="ts", by="card_id", direction="backward")
latest = snapshots.sort_values("ts").groupby("card_id").tail(1)[["card_id", "avg_spend_30d"]]
naive = transactions.merge(latest, on="card_id")

print("point-in-time join (correct):")
print(point_in_time.sort_values(["card_id", "ts"])[["card_id", "ts", "amount", "avg_spend_30d", "is_fraud"]].to_string(index=False))
print()
print("naive join on latest snapshot (leaks the future):")
print(naive.sort_values(["card_id", "ts"])[["card_id", "ts", "amount", "avg_spend_30d", "is_fraud"]].to_string(index=False))

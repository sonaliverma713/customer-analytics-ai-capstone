
import os, sqlite3, time
import pandas as pd
import numpy as np
import duckdb

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
OUT = os.path.join(BASE, "outputs")
DB = os.path.join(ROOT, "data", "care.db")
os.makedirs(OUT, exist_ok=True)

# SQLite ROUND uses half-away-from-zero; pandas may use half-to-even.
# A tolerance of 0.01 + 1e-9 handles these exact-half rounding differences.

subs = pd.read_csv(os.path.join(ROOT, "part_a/data/clean/subscribers.csv"))
tickets = pd.read_csv(os.path.join(ROOT, "part_a/data/clean/tickets.csv"))
usage = pd.read_csv(os.path.join(ROOT, "part_a/data/clean/monthly_usage.csv"))
plans = pd.read_csv(os.path.join(BASE, "data/plans.csv"))

con = sqlite3.connect(DB)

# q02: plan summary
q02 = subs.groupby("plan_id").agg(
    subscribers=("subscriber_id", "count"),
    avg_charges_inr=("monthly_charges_inr", "mean"),
    churn_rate_pct=("churned", lambda x: x.mean() * 100)
).reset_index()
q02["avg_charges_inr"] = q02["avg_charges_inr"].round(2)
q02["churn_rate_pct"] = q02["churn_rate_pct"].round(2)

# q03: all plans, including unused plans
q03 = plans[["plan_id", "plan_name"]].merge(
    subs.groupby("plan_id").size().rename("subscribers"),
    on="plan_id", how="left"
)
q03["subscribers"] = q03["subscribers"].fillna(0).astype(int)

# q05: set operations
billing = set(tickets.loc[tickets["category"].str.lower() == "billing", "subscriber_id"].dropna().unique())
router = set(tickets.loc[tickets["category"].str.lower() == "router", "subscriber_id"].dropna().unique())
q05 = pd.DataFrame([{
    "n_union_all": len(billing) + len(router),
    "n_union": len(billing | router),
    "n_intersect": len(billing & router),
    "n_billing_only": len(billing - router)
}])

# q07: rankings per city
q07 = subs[["city", "subscriber_id", "monthly_charges_inr"]].copy()
q07["row_num"] = q07.groupby("city")["monthly_charges_inr"].rank(
    method="first", ascending=False
).astype(int)
q07["rnk"] = q07.groupby("city")["monthly_charges_inr"].rank(
    method="min", ascending=False
).astype(int)
q07["dense_rnk"] = q07.groupby("city")["monthly_charges_inr"].rank(
    method="dense", ascending=False
).astype(int)
q07["city_avg_charges_inr"] = q07.groupby("city")["monthly_charges_inr"].transform("mean").round(2)
q07 = q07.sort_values(["city", "row_num"])
q07 = q07[q07["row_num"] <= 3].reset_index(drop=True)

# q08: October/September usage and 3-month moving average
usage = usage.sort_values(["subscriber_id", "month"]).copy()
usage["usage_3m_avg_gb"] = usage.groupby("subscriber_id")["data_gb"].transform(
    lambda x: x.rolling(3, min_periods=3).mean()
)
october = usage[usage["month"].astype(str).str.endswith("10")].copy()
september = usage[usage["month"].astype(str).str.endswith("09")][
    ["subscriber_id", "data_gb"]
].rename(columns={"data_gb": "usage_sep_gb"})

q08 = october[["subscriber_id", "data_gb", "usage_3m_avg_gb"]].rename(
    columns={"data_gb": "usage_oct_gb"}
).merge(september, on="subscriber_id", how="left")

q08["usage_change_pct"] = (
    (q08["usage_oct_gb"] - q08["usage_sep_gb"]) /
    q08["usage_sep_gb"] * 100
).round(2)
q08["usage_3m_avg_gb"] = q08["usage_3m_avg_gb"].round(2)
q08 = q08[[
    "subscriber_id", "usage_oct_gb", "usage_sep_gb",
    "usage_change_pct", "usage_3m_avg_gb"
]].sort_values("subscriber_id").reset_index(drop=True)

# Compare pandas results with SQL outputs
comparisons = []
for name, other in [
    ("q02_plan_summary", q02),
    ("q03_plan_leftjoin", q03),
    ("q05_set_operations", q05),
    ("q07_top_per_city", q07),
    ("q08_usage_trend", q08)
]:
    sql = pd.read_csv(os.path.join(OUT, name + ".csv"))
    other = other[sql.columns]
    sql = sql.reset_index(drop=True)
    other = other.reset_index(drop=True)
    match = len(sql) == len(other)
    if match:
        for col in sql.columns:
            if pd.api.types.is_numeric_dtype(sql[col]):
                match = match and np.allclose(
                    sql[col].fillna(-999999),
                    other[col].fillna(-999999),
                    atol=0.01 + 1e-9, rtol=0
                )
            else:
                match = match and sql[col].fillna("").equals(other[col].fillna(""))
    comparisons.append({
        "query": name, "engine": "pandas",
        "rows_sql": len(sql), "rows_other": len(other), "match": bool(match)
    })

# DuckDB q07 comparison
duckdb.register("subscribers", subs)
duck_q07 = duckdb.sql("""
SELECT city, subscriber_id, monthly_charges_inr,
       ROW_NUMBER() OVER (PARTITION BY city ORDER BY monthly_charges_inr DESC, subscriber_id) AS row_num,
       RANK() OVER (PARTITION BY city ORDER BY monthly_charges_inr DESC) AS rnk,
       DENSE_RANK() OVER (PARTITION BY city ORDER BY monthly_charges_inr DESC) AS dense_rnk,
       ROUND(AVG(monthly_charges_inr) OVER (PARTITION BY city), 2) AS city_avg_charges_inr
FROM subscribers
QUALIFY row_num <= 3
ORDER BY city, row_num
""").df()

sql_q07 = pd.read_csv(os.path.join(OUT, "q07_top_per_city.csv"))
duck_match = len(sql_q07) == len(duck_q07)
if duck_match:
    for col in sql_q07.columns:
        if pd.api.types.is_numeric_dtype(sql_q07[col]):
            duck_match = duck_match and np.allclose(
                sql_q07[col], duck_q07[col],
                atol=0.01 + 1e-9, rtol=0
            )
        else:
            duck_match = duck_match and sql_q07[col].equals(duck_q07[col])

comparisons.append({
    "query": "q07_top_per_city", "engine": "duckdb",
    "rows_sql": len(sql_q07), "rows_other": len(duck_q07),
    "match": bool(duck_match)
})

pd.DataFrame(comparisons).to_csv(
    os.path.join(OUT, "sql_pandas_reconciliation.csv"), index=False
)

# q01 without LIMIT/OFFSET
q01 = open(os.path.join(BASE, "queries.sql"), encoding="utf-8").read()
q01 = q01.split("-- name: q01_filter", 1)[1].split("-- name:", 1)[0]
q01 = q01.replace("LIMIT 10 OFFSET 5", "").replace("LIMIT 10 OFFSET 5;", "")
q01 = q01.strip().rstrip(";") + ";"
q01_count = pd.read_sql_query(q01, con).shape[0]
with open(os.path.join(OUT, "q01_unpaged_rows.txt"), "w") as f:
    f.write(str(q01_count))

# Copy q09 feature output to required filename
pd.read_csv(os.path.join(OUT, "q09_features.csv")).to_csv(
    os.path.join(OUT, "subscriber_features.csv"), index=False
)

# Engine timings for q07 and q08
timings = []
for query_name in ["q07_top_per_city", "q08_usage_trend"]:
    sql = open(os.path.join(BASE, "queries.sql"), encoding="utf-8").read()
    sql = sql.split("-- name: " + query_name, 1)[1].split("-- name:", 1)[0].strip()

    start = time.perf_counter()
    pd.read_sql_query(sql, con)
    timings.append({"engine": "SQLite", "query": query_name, "seconds": time.perf_counter() - start})

    start = time.perf_counter()
    if query_name == "q07_top_per_city":
        _ = q07.copy()
    else:
        _ = q08.copy()
    timings.append({"engine": "pandas", "query": query_name, "seconds": time.perf_counter() - start})

    start = time.perf_counter()
    duckdb.register("subscribers", subs)
    duckdb.register("monthly_usage", usage)
    if query_name == "q07_top_per_city":
        duckdb.sql("""
        SELECT city, subscriber_id, monthly_charges_inr,
        ROW_NUMBER() OVER (PARTITION BY city ORDER BY monthly_charges_inr DESC, subscriber_id) row_num,
        RANK() OVER (PARTITION BY city ORDER BY monthly_charges_inr DESC) rnk,
        DENSE_RANK() OVER (PARTITION BY city ORDER BY monthly_charges_inr DESC) dense_rnk,
        ROUND(AVG(monthly_charges_inr) OVER (PARTITION BY city), 2) city_avg_charges_inr
        FROM subscribers QUALIFY row_num <= 3
        """).df()
    else:
        duckdb.sql("""
        WITH u AS (
          SELECT subscriber_id, month, data_gb,
          LAG(data_gb) OVER (PARTITION BY subscriber_id ORDER BY month) AS prev_gb,
          AVG(data_gb) OVER (PARTITION BY subscriber_id ORDER BY month
             ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS avg3
          FROM monthly_usage
        )
        SELECT * FROM u WHERE month LIKE '%10'
        """).df()
    timings.append({"engine": "DuckDB", "query": query_name, "seconds": time.perf_counter() - start})

pd.DataFrame(timings).to_csv(os.path.join(OUT, "engine_comparison.csv"), index=False)
con.close()

print("Reconciliation complete.")
print(pd.DataFrame(comparisons).to_string(index=False))
print("q01 unpaged rows:", q01_count)
print("Created subscriber_features.csv and engine_comparison.csv")

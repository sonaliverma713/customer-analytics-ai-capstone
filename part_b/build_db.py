
import sqlite3
import pandas as pd
import os
import csv

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)

DB = os.path.join(ROOT, "data", "care.db")
OUT = os.path.join(BASE, "outputs")

os.makedirs(os.path.dirname(DB), exist_ok=True)
os.makedirs(OUT, exist_ok=True)

def connect():
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    return con

con = connect()

with open(os.path.join(BASE, "schema.sql"), encoding="utf-8") as f:
    con.executescript(f.read())

# Load source datasets
plans = pd.read_csv(os.path.join(BASE, "data", "plans.csv"))
agents = pd.read_csv(os.path.join(BASE, "data", "agents.csv"))
subs = pd.read_csv(os.path.join(ROOT, "part_a/data/clean/subscribers.csv"))
tickets = pd.read_csv(os.path.join(ROOT, "part_a/data/clean/tickets.csv"))
usage = pd.read_csv(os.path.join(ROOT, "part_a/data/clean/monthly_usage.csv"))

# Clear tables before loading
for table in ["monthly_usage", "tickets", "subscribers", "agents", "plans"]:
    con.execute(f"DELETE FROM {table}")

plans.to_sql("plans", con, if_exists="append", index=False)
agents.to_sql("agents", con, if_exists="append", index=False)

subs["autopay"] = subs["autopay"].map({"Yes": 1, "No": 0})

sub_cols = [
    "subscriber_id", "name", "phone", "city", "country", "plan_id",
    "contract", "tenure_months", "monthly_charges_inr",
    "support_calls_30d", "autopay", "signup_date",
    "cancellation_reason", "retention_offer_declined", "churned",
    "billing_mismatch", "signup_date_invalid"
]

# Country and support_calls defaults are handled by schema
subs["country"] = "India"

subs[sub_cols].to_sql("subscribers", con, if_exists="append", index=False)
tickets.to_sql("tickets", con, if_exists="append", index=False)
usage.to_sql("monthly_usage", con, if_exists="append", index=False)

# Database row counts
tables = ["plans", "subscribers", "agents", "tickets", "monthly_usage"]
counts = []

for table in tables:
    n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    counts.append({"table": table, "rows": n})

pd.DataFrame(counts).to_csv(os.path.join(OUT, "db_counts.csv"), index=False)

# Constraint tests
test_results = []

base = subs[sub_cols].iloc[0].to_dict()
sub_columns = sub_cols

def test_insert(test_name, table, data):
    try:
        columns = list(data.keys())
        placeholders = ",".join(["?"] * len(columns))
        sql = f"INSERT INTO {table} ({','.join(columns)}) VALUES ({placeholders})"
        con.execute(sql, [data[c] for c in columns])
        test_results.append({
            "test": test_name, "raised": False, "message": "No error"
        })
    except sqlite3.IntegrityError as e:
        test_results.append({
            "test": test_name, "raised": True, "message": str(e)
        })
    finally:
        con.rollback()

# 1. Unknown plan
row = base.copy()
row["subscriber_id"] = "STEST1"
row["phone"] = "9999999001"
row["plan_id"] = "P99"
test_insert("fk_unknown_plan", "subscribers", row)

# 2. Duplicate primary key
row = base.copy()
row["phone"] = "9999999002"
test_insert("pk_duplicate", "subscribers", row)

# 3. Duplicate phone
row = base.copy()
row["subscriber_id"] = "STEST2"
test_insert("unique_phone", "subscribers", row)

# 4. NULL name
row = base.copy()
row["subscriber_id"] = "STEST3"
row["phone"] = "9999999003"
row["name"] = None
test_insert("not_null_name", "subscribers", row)

# 5. Unknown subscriber in ticket
ticket = tickets.iloc[0].to_dict()
ticket["ticket_id"] = "TTEST9999"
ticket["subscriber_id"] = "S9999"

test_insert("fk_unknown_subscriber", "tickets", ticket)

# 6. Check default values
row = base.copy()
row["subscriber_id"] = "STEST4"
row["phone"] = "9999999004"
row.pop("country")
row.pop("support_calls_30d")

con.execute(
    f"INSERT INTO subscribers ({','.join(row.keys())}) "
    f"VALUES ({','.join(['?'] * len(row))})",
    list(row.values())
)

defaults = con.execute(
    "SELECT country, support_calls_30d FROM subscribers WHERE subscriber_id='STEST4'"
).fetchone()

test_results.append({
    "test": "defaults",
    "raised": False,
    "message": f"country={defaults[0]};support_calls_30d={defaults[1]}"
})
con.rollback()

pd.DataFrame(test_results).to_csv(
    os.path.join(OUT, "constraint_tests.csv"), index=False
)

print(pd.DataFrame(test_results))

con.close()

print("Database loaded successfully.")
print(pd.DataFrame(counts))

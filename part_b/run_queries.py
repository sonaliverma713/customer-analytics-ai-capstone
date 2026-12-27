
import sqlite3
import pandas as pd
import os

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.abspath(os.path.join(BASE, "..", "data", "care.db"))
OUT = os.path.join(BASE, "outputs")

os.makedirs(OUT, exist_ok=True)

con = sqlite3.connect(DB)
con.execute("PRAGMA foreign_keys = ON")

with open(os.path.join(BASE, "queries.sql"), encoding="utf-8") as f:
    content = f.read()

queries = {}
for block in content.split("-- name:")[1:]:
    name, sql = block.split("\n", 1)
    queries[name.strip()] = sql.strip()

for name, sql in queries.items():
    df = pd.read_sql_query(sql, con)
    df.to_csv(os.path.join(OUT, f"{name}.csv"), index=False)
    print(f"{name}: {len(df)} rows")

con.close()
print("All SQL queries executed.")

import json
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "part_e" / "outputs"
OUT.mkdir(parents=True, exist_ok=True)

# Load datasets
tickets = pd.read_csv(ROOT / "part_a/data/clean/tickets.csv")
extraction = pd.read_csv(OUT / "extraction_results.csv")
churn = pd.read_csv(ROOT / "part_d/outputs/churn_scores.csv")
features = pd.read_csv(ROOT / "part_b/outputs/subscriber_features.csv")

# Keep accepted extraction results
accepted = extraction[
    extraction["status"] == "accepted"
].copy()

# Join ticket information
accepted = accepted.merge(
    tickets[["ticket_id", "subscriber_id", "created_at"]],
    on="ticket_id",
    how="left",
    validate="one_to_one"
)

# Join churn scores
accepted = accepted.merge(
    churn[["subscriber_id", "churn_probability", "risk_band"]],
    on="subscriber_id",
    how="left",
    validate="many_to_one"
)

# Sort priorities
urgency_order = {
    "urgent": 0,
    "normal": 1,
    "low": 2
}

risk_order = {
    "High": 0,
    "Medium": 1,
    "Low": 2
}

accepted["urgency_rank"] = accepted["urgency"].map(urgency_order)
accepted["risk_rank"] = accepted["risk_band"].map(risk_order)

if accepted[["urgency_rank", "risk_rank"]].isna().any().any():
    raise ValueError("Missing or unexpected urgency/risk band values.")

# Queue 1: urgency only
urgency_only = accepted.sort_values(
    ["urgency_rank", "created_at", "ticket_id"],
    kind="stable"
).head(25)

# Queue 2: urgency + churn risk
risk_aware = accepted.sort_values(
    ["urgency_rank", "risk_rank", "created_at", "ticket_id"],
    kind="stable"
).head(25)

# Save risk-aware priority queue
priority_queue = risk_aware[
    [
        "ticket_id",
        "subscriber_id",
        "urgency",
        "issue_type",
        "risk_band",
        "churn_probability"
    ]
].copy()

priority_queue.to_csv(
    OUT / "priority_queue.csv",
    index=False
)

# Calculate churn rates using distinct subscribers
subscriber_churn = features[
    ["subscriber_id", "churned"]
].drop_duplicates("subscriber_id")

base_churn_rate = subscriber_churn["churned"].mean()

def evaluate_queue(queue):
    distinct_ids = queue["subscriber_id"].drop_duplicates()

    joined = subscriber_churn[
        subscriber_churn["subscriber_id"].isin(distinct_ids)
    ]

    return len(joined), joined["churned"].mean()

urgency_count, urgency_rate = evaluate_queue(urgency_only)
risk_count, risk_rate = evaluate_queue(risk_aware)

evaluation = {
    "base_churn_rate": float(base_churn_rate),
    "urgency_only_distinct_subscribers": int(urgency_count),
    "urgency_only_churn_rate": float(urgency_rate),
    "risk_aware_distinct_subscribers": int(risk_count),
    "risk_aware_churn_rate": float(risk_rate),
    "risk_aware_lift": float(risk_rate / base_churn_rate),
    "urgency_only_low_band_tickets": int(
        (urgency_only["risk_band"] == "Low").sum()
    )
}

with open(OUT / "queue_evaluation.json", "w") as f:
    json.dump(evaluation, f, indent=2)

print("Priority queue created:", len(priority_queue), "rows")
print("\nFirst 10 priority tickets:")
print(priority_queue.head(10).to_string(index=False))

print("\nQueue evaluation:")
print(json.dumps(evaluation, indent=2))

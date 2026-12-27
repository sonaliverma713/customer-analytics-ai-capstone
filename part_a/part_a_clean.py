
import os
import json
import hashlib
import random
import re
from datetime import datetime

import numpy as np
import pandas as pd

from mock_api import MockTicketAPI
from part_a_ingest import fetch_all
from schema_check import SCHEMA, validate_record


# ---------------------------------------------------------
# 1. DIRECTORIES AND CONSTANTS
# ---------------------------------------------------------

os.makedirs("data/clean", exist_ok=True)
os.makedirs("outputs", exist_ok=True)

RAW_PATH = "data/raw_subscribers.csv"
PLANS_PATH = "data/plans.csv"
USAGE_PATH = "data/monthly_usage.csv"

SUBSCRIBER_COLUMNS = [
    "subscriber_id", "name", "phone", "city", "plan_id",
    "contract", "tenure_months", "monthly_charges_inr",
    "support_calls_30d", "autopay", "signup_date",
    "cancellation_reason", "retention_offer_declined",
    "churned", "tenure_months_imputed",
    "monthly_charges_inr_imputed",
    "support_calls_30d_imputed", "billing_mismatch",
    "signup_date_invalid"
]


# ---------------------------------------------------------
# 2. BASIC CLEANING HELPERS
# ---------------------------------------------------------

def missing_value(value):
    if value is None:
        return True
    return str(value).strip().lower() in ("", "na", "null", "none", "nan")


def safe_number(value):
    try:
        number = float(value)
        return number if np.isfinite(number) else np.nan
    except (ValueError, TypeError):
        return np.nan


def read_source(path):
    df = pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False
    )

    for col in df.columns:
        df[col] = (
            df[col]
            .astype(str)
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
        )

        if col != "cancellation_reason":
            df[col] = df[col].map(
                lambda x: np.nan if missing_value(x) else x
            )

    return df


# ---------------------------------------------------------
# 3. AUDIT REPORT
# ---------------------------------------------------------


def create_audit_report(raw, plans):

    plan_ids = set(plans["plan_id"].astype(str).str.strip())

    def is_missing_value(value):
        return (
            value is None
            or pd.isna(value)
            or str(value).strip().lower() in ("", "na", "null", "none", "nan")
        )

    exact_duplicates = int(raw.duplicated().sum())

    after_exact = raw.drop_duplicates(keep="first")

    key_duplicates = int(
        after_exact.duplicated(
            subset=["subscriber_id"],
            keep="first"
        ).sum()
    )

    tenure = pd.to_numeric(raw["tenure_months"], errors="coerce")
    charges = pd.to_numeric(raw["monthly_charges_inr"], errors="coerce")
    support = pd.to_numeric(raw["support_calls_30d"], errors="coerce")
    total = pd.to_numeric(raw["total_billed_inr"], errors="coerce")

    billing_valid = (
        tenure.between(1, 72)
        & (charges > 0)
        & total.notna()
    )

    billing_mismatch = (
        billing_valid
        & ((total - tenure * charges).abs() > 0.01)
    )

    missing_plan = raw["plan_id"].map(is_missing_value)

    unknown_plan = (
        ~missing_plan
        & ~raw["plan_id"].astype(str).str.strip().isin(plan_ids)
    )

    audit = {
        "rows": len(raw),
        "exact_duplicate_rows": exact_duplicates,
        "key_duplicate_rows_after_exact": key_duplicates,

        "missing_tenure_months": int(
            raw["tenure_months"].map(is_missing_value).sum()
        ),

        "missing_monthly_charges_inr": int(
            raw["monthly_charges_inr"].map(is_missing_value).sum()
        ),

        "missing_support_calls_30d": int(
            raw["support_calls_30d"].map(is_missing_value).sum()
        ),

        "missing_plan_id": int(missing_plan.sum()),

        "contract_distinct_raw": int(raw["contract"].nunique()),
        "city_distinct_raw": int(raw["city"].nunique()),

        "tenure_out_of_range": int(
            ((tenure < 1) | (tenure > 72)).sum()
        ),

        "monthly_charges_not_positive": int(
            (charges <= 0).sum()
        ),

        "billing_total_mismatch": int(billing_mismatch.sum()),

        "unparseable_signup_date": int(
            pd.to_datetime(raw["signup_date"], errors="coerce").isna().sum()
        ),

        "unknown_plan_id": int(unknown_plan.sum())
    }

    pd.DataFrame(
        [{"metric": k, "value": v} for k, v in audit.items()]
    ).to_csv("outputs/audit_report.csv", index=False)

    return audit



# ---------------------------------------------------------
# 4. SCHEMA VALIDATION REPORT
# ---------------------------------------------------------

def create_validation_report(raw, clean):

    results = []

    for stage, df in [("raw", raw), ("clean", clean)]:

        counts = {}
        rows_with_errors = 0

        for _, row in df.iterrows():

            errors = validate_record(
                row.to_dict(),
                SCHEMA
            )

            if errors:
                rows_with_errors += 1

            for field, rule in errors:
                counts[(field, rule)] = (
                    counts.get((field, rule), 0) + 1
                )

        for (field, rule), count in sorted(counts.items()):
            results.append({
                "stage": stage,
                "field": field,
                "rule": rule,
                "violations": count
            })

        results.append({
            "stage": stage,
            "field": "ALL",
            "rule": "rows_with_any_violation",
            "violations": rows_with_errors
        })

    pd.DataFrame(
        results,
        columns=["stage", "field", "rule", "violations"]
    ).to_csv(
        "outputs/validation_report.csv",
        index=False
    )


# ---------------------------------------------------------
# 5. SUBSCRIBER CLEANING
# ---------------------------------------------------------

def clean_subscribers(raw_input, plans):

    df = raw_input.copy()

    # Normalize selected text fields
    df["name"] = df["name"].str.title()

    df["phone"] = (
        df["phone"]
        .str.replace(r"\D", "", regex=True)
        .str[-10:]
    )

    df["contract"] = (
        df["contract"]
        .str.lower()
        .str.replace(" ", "-", regex=False)
        .replace({"mnth-to-month": "month-to-month"})
    )

    df["city"] = df["city"].str.title()

    # Exact duplicate removal
    before = len(df)
    df = df.drop_duplicates(keep="first").copy()
    exact_dropped = before - len(df)

    # Latest last_updated wins; later file position wins ties
    df["_file_order"] = np.arange(len(df))

    df["_last_updated_sort"] = pd.to_datetime(
        df["last_updated"],
        errors="coerce"
    )

    before = len(df)

    df = (
        df.sort_values(
            ["subscriber_id", "_last_updated_sort", "_file_order"],
            kind="stable"
        )
        .drop_duplicates(
            subset=["subscriber_id"],
            keep="last"
        )
        .copy()
    )

    stale_dropped = before - len(df)

    df = df.drop(
        columns=["_file_order", "_last_updated_sort"]
    )

    # Reject missing and unknown plans
    valid_plans = set(plans["plan_id"].astype(str))

    rejected = []

    for _, row in df.iterrows():

        if missing_value(row["plan_id"]):
            rejected.append({
                "entity": "subscriber",
                "record_id": row["subscriber_id"],
                "reason": "missing_plan_id"
            })

        elif row["plan_id"] not in valid_plans:
            rejected.append({
                "entity": "subscriber",
                "record_id": row["subscriber_id"],
                "reason": "unknown_plan_id"
            })

    valid_mask = df["plan_id"].isin(valid_plans)
    df = df[valid_mask].copy()

    # Numeric conversion
    numeric_columns = [
        "tenure_months",
        "monthly_charges_inr",
        "support_calls_30d",
        "total_billed_inr",
        "retention_offer_declined",
        "churned"
    ]

    for col in numeric_columns:
        df[col] = df[col].map(safe_number)

    # Record missing/invalid status before imputation
    df["tenure_months_imputed"] = (
        df["tenure_months"].isna()
        | ~df["tenure_months"].between(1, 72)
    )

    df["monthly_charges_inr_imputed"] = (
        df["monthly_charges_inr"].isna()
        | (df["monthly_charges_inr"] <= 0)
    )

    df["support_calls_30d_imputed"] = (
        df["support_calls_30d"].isna()
    )

    # Apply business validity rules
    df.loc[
        ~df["tenure_months"].between(1, 72),
        "tenure_months"
    ] = np.nan

    df.loc[
        df["monthly_charges_inr"] <= 0,
        "monthly_charges_inr"
    ] = np.nan

    # Imputation: tenure median
    tenure_median = df["tenure_months"].median()

    df["tenure_months"] = (
        df["tenure_months"].fillna(tenure_median)
    )

    # Imputation: support-call median
    support_median = df["support_calls_30d"].median()

    df["support_calls_30d"] = (
        df["support_calls_30d"].fillna(support_median)
    )

    # Imputation: plan-specific charge median
    plan_medians = (
        df.groupby("plan_id")["monthly_charges_inr"].median()
    )

    df["monthly_charges_inr"] = df.apply(
        lambda row: (
            plan_medians.loc[row["plan_id"]]
            if pd.isna(row["monthly_charges_inr"])
            else row["monthly_charges_inr"]
        ),
        axis=1
    )

    # Date parsing
    parsed_dates = pd.to_datetime(
        df["signup_date"],
        errors="coerce"
    )

    df["signup_date_invalid"] = parsed_dates.isna()

    df["signup_date"] = (
        parsed_dates.dt.strftime("%Y-%m-%d").fillna("")
    )

    # Billing mismatch: only non-imputed records
    expected_bill = (
        df["tenure_months"] *
        df["monthly_charges_inr"]
    )

    df["billing_mismatch"] = (
        ~df["tenure_months_imputed"]
        & ~df["monthly_charges_inr_imputed"]
        & ~np.isclose(
            df["total_billed_inr"].fillna(0),
            expected_bill.fillna(0),
            atol=0.01
        )
    )

    # Required integer columns
    for col in [
        "tenure_months",
        "support_calls_30d",
        "retention_offer_declined",
        "churned"
    ]:
        df[col] = df[col].astype(int)

    # Boolean columns
    boolean_columns = [
        "tenure_months_imputed",
        "monthly_charges_inr_imputed",
        "support_calls_30d_imputed",
        "billing_mismatch",
        "signup_date_invalid"
    ]

    for col in boolean_columns:
        df[col] = df[col].astype(bool)

    # Remove intermediate field
    df = df.sort_values(
        "subscriber_id",
        kind="stable"
    ).reset_index(drop=True)

    df = df[SUBSCRIBER_COLUMNS]

    return df, {
        "exact_duplicates_dropped": exact_dropped,
        "stale_key_duplicates_dropped": stale_dropped,
        "rejected_subscribers": len(rejected),
        "imputed_tenure_months": int(df["tenure_months_imputed"].sum()),
        "imputed_monthly_charges_inr": int(df["monthly_charges_inr_imputed"].sum()),
        "imputed_support_calls_30d": int(df["support_calls_30d_imputed"].sum()),
        "billing_mismatch_flagged": int(df["billing_mismatch"].sum()),
        "signup_date_invalid_flagged": int(df["signup_date_invalid"].sum())
    }, rejected


# ---------------------------------------------------------
# 6. TICKET AND USAGE CLEANING
# ---------------------------------------------------------

def clean_tickets_and_usage(subscribers):

    tickets, _ = fetch_all(
        MockTicketAPI(),
        per_page=50,
        sleep=lambda seconds: None
    )

    ticket_df = pd.DataFrame(tickets)

    valid_ids = set(subscribers["subscriber_id"])

    rejected = []

    ticket_df = ticket_df.copy()

    orphan_ticket_mask = (
        ~ticket_df["subscriber_id"].isin(valid_ids)
    )

    for _, row in ticket_df[orphan_ticket_mask].iterrows():
        rejected.append({
            "entity": "ticket",
            "record_id": row["ticket_id"],
            "reason": "orphan_subscriber"
        })

    ticket_df = ticket_df[~orphan_ticket_mask].copy()

    # Parse ticket dates
    ticket_df["created_at"] = (
        pd.to_datetime(
            ticket_df["created_at"],
            errors="coerce"
        ).dt.strftime("%Y-%m-%d %H:%M:%S")
    )

    # Keep open ticket resolution_hours empty
    ticket_df["resolution_hours"] = (
        ticket_df["resolution_hours"].map(
            lambda x: "" if missing_value(x) else x
        )
    )

    ticket_columns = list(tickets[0].keys())

    ticket_df = (
        ticket_df[ticket_columns]
        .sort_values("ticket_id")
        .reset_index(drop=True)
    )

    ticket_df.to_csv(
        "data/clean/tickets.csv",
        index=False
    )

    # Monthly usage
    usage = read_source(USAGE_PATH)

    orphan_usage_mask = (
        ~usage["subscriber_id"].isin(valid_ids)
    )

    for _, row in usage[orphan_usage_mask].iterrows():
        rejected.append({
            "entity": "monthly_usage",
            "record_id": (
                str(row["subscriber_id"]) + "|" + str(row["month"])
            ),
            "reason": "orphan_subscriber"
        })

    usage = usage[~orphan_usage_mask].copy()

    usage = usage.sort_values(
        ["subscriber_id", "month"],
        kind="stable"
    ).reset_index(drop=True)

    usage.to_csv(
        "data/clean/monthly_usage.csv",
        index=False
    )

    return (
        len(ticket_df),
        len(usage),
        int(orphan_ticket_mask.sum()),
        int(orphan_usage_mask.sum()),
        rejected
    )


# ---------------------------------------------------------
# 7. IMPUTATION EXPERIMENT
# ---------------------------------------------------------

def imputation_experiment(raw, clean):

    # Identify originally valid charge observations.
    retained = raw.drop_duplicates(
        subset=["subscriber_id"],
        keep="last"
    ).copy()

    retained = retained[
        retained["subscriber_id"].isin(clean["subscriber_id"])
    ].copy()

    retained["original_charge"] = retained[
        "monthly_charges_inr"
    ].map(safe_number)

    retained = retained[
        retained["original_charge"].notna()
        & (retained["original_charge"] > 0)
    ].copy()

    retained = retained.sort_values(
        "subscriber_id",
        kind="stable"
    ).reset_index(drop=True)

    # Match cleaned subscriber rows
    clean_lookup = clean.set_index("subscriber_id")

    retained["plan_id"] = retained["subscriber_id"].map(
        clean_lookup["plan_id"]
    )

    n = len(retained)

    if n < 200:
        raise ValueError("Not enough valid charge observations.")

    rng = random.Random(7)
    hidden_indices = rng.sample(range(n), 200)

    hidden = retained.iloc[hidden_indices].copy()
    remaining = retained.drop(index=hidden_indices).copy()

    global_mean = remaining["original_charge"].mean()
    global_median = remaining["original_charge"].median()

    plan_medians = (
        remaining.groupby("plan_id")["original_charge"].median()
    )

    plan_predictions = hidden["plan_id"].map(plan_medians)

    plan_predictions = plan_predictions.fillna(global_median)

    results = [
        {
            "strategy": "global_mean",
            "mae_inr": float(
                np.mean(
                    np.abs(hidden["original_charge"] - global_mean)
                )
            )
        },
        {
            "strategy": "global_median",
            "mae_inr": float(
                np.mean(
                    np.abs(hidden["original_charge"] - global_median)
                )
            )
        },
        {
            "strategy": "plan_median",
            "mae_inr": float(
                np.mean(
                    np.abs(hidden["original_charge"] - plan_predictions)
                )
            )
        }
    ]

    pd.DataFrame(results).to_csv(
        "outputs/imputation_experiment.csv",
        index=False
    )


# ---------------------------------------------------------
# 8. FULL CLEANING RUN
# ---------------------------------------------------------

def full_run():

    raw = read_source(RAW_PATH)

    plans = pd.read_csv(
        PLANS_PATH,
        dtype=str,
        keep_default_na=False
    )

    subscribers, stats, rejected_subscribers = (
        clean_subscribers(raw, plans)
    )

    subscribers.to_csv(
        "data/clean/subscribers.csv",
        index=False
    )

    ticket_count, usage_count, rejected_tickets, rejected_usage, other_rejections = (
        clean_tickets_and_usage(subscribers)
    )

    rejected_rows = (
        rejected_subscribers + other_rejections
    )

    pd.DataFrame(
        rejected_rows,
        columns=["entity", "record_id", "reason"]
    ).to_csv(
        "outputs/rejected_rows.csv",
        index=False
    )

    stats.update({
        "subscribers_out": len(subscribers),
        "tickets_out": ticket_count,
        "usage_rows_out": usage_count,
        "rejected_tickets": rejected_tickets,
        "rejected_usage_rows": rejected_usage
    })

    return raw, subscribers, stats


# ---------------------------------------------------------
# 9. MAIN
# ---------------------------------------------------------

def main():

    # Read original input for reports
    raw = pd.read_csv(
    RAW_PATH,
    dtype=str,
    keep_default_na=False
)

    plans = pd.read_csv(
        PLANS_PATH,
        dtype=str,
        keep_default_na=False
    )

    # Audit
    create_audit_report(raw, plans)

    # First complete run
    raw, clean, stats = full_run()

    hash_run1 = hashlib.sha256(
        open(
            "data/clean/subscribers.csv",
            "rb"
        ).read()
    ).hexdigest()

    # Validation report
    create_validation_report(raw, clean)

    # Imputation experiment
    imputation_experiment(raw, clean)

    # Second independent complete run
    raw2, clean2, stats2 = full_run()

    hash_run2 = hashlib.sha256(
        open(
            "data/clean/subscribers.csv",
            "rb"
        ).read()
    ).hexdigest()

    stats["sha256_run1"] = hash_run1
    stats["sha256_run2"] = hash_run2

    if hash_run1 != hash_run2:
        raise RuntimeError("Cleaning is not reproducible!")

    # Validation after second run
    create_validation_report(raw2, clean2)

    with open(
        "outputs/clean_log.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(stats, f, indent=4)

    print("PART A CLEANING COMPLETED")
    print(json.dumps(stats, indent=4))
    print("\nAll required output files generated.")
    print("Reproducibility check:", hash_run1 == hash_run2)


if __name__ == "__main__":
    main()

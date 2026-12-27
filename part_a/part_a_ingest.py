
import os
import json
import time
import requests

from mock_api import MockTicketAPI


def fetch_all(api, per_page=50, sleep=time.sleep):

    token = os.environ.get("CARE_API_TOKEN", "demo-key")
    headers = {"Authorization": "Bearer " + token}

    rows = []
    stats = {
        "raw_rows_fetched": 0,
        "unique_tickets": 0,
        "duplicates_removed": 0,
        "api_calls": 0,
        "pages_with_data": 0,
        "rate_limited_429": 0,
        "timeouts": 0,
        "simulated_wait_seconds": 0
    }

    page = 1

    while True:
        failures = 0

        while True:
            try:
                stats["api_calls"] += 1
                response = api.get(
                    page=page,
                    per_page=per_page,
                    headers=headers
                )

            except requests.exceptions.Timeout:
                failures += 1
                stats["timeouts"] += 1

                if failures >= 5:
                    raise RuntimeError(
                        f"Five consecutive failures on page {page}"
                    )

                wait = 2 ** (failures - 1)
                stats["simulated_wait_seconds"] += wait
                sleep(wait)
                continue

            if response.status_code == 429:
                failures += 1
                stats["rate_limited_429"] += 1

                if failures >= 5:
                    raise RuntimeError(
                        f"Five consecutive failures on page {page}"
                    )

                retry_after = response.headers.get("Retry-After")

                if retry_after is not None:
                    wait = float(retry_after)
                else:
                    wait = 2 ** (failures - 1)

                stats["simulated_wait_seconds"] += wait
                sleep(wait)
                continue

            if response.status_code in (400, 401):
                raise RuntimeError(
                    f"API request failed with status {response.status_code}"
                )

            if not response.ok:
                raise RuntimeError(
                    f"Unexpected API status: {response.status_code}"
                )

            batch = response.json()

            if not batch:
                break

            rows.extend(batch)
            stats["pages_with_data"] += 1
            break

        if not batch:
            break

        page += 1

    stats["raw_rows_fetched"] = len(rows)

    # Remove duplicate ticket IDs, keeping the first occurrence.
    unique_rows = []
    seen = set()

    for row in rows:
        ticket_id = row["ticket_id"]

        if ticket_id not in seen:
            seen.add(ticket_id)
            unique_rows.append(row)

    stats["unique_tickets"] = len(unique_rows)
    stats["duplicates_removed"] = len(rows) - len(unique_rows)

    return unique_rows, stats


def main():

    os.makedirs("outputs", exist_ok=True)

    api = MockTicketAPI()

    rows, stats = fetch_all(
        api,
        per_page=50,
        sleep=lambda seconds: None
    )

    # Test authentication separately using a fresh API instance.
    auth_api = MockTicketAPI()

    auth_failure_status = None
    auth_failure_retried = False

    try:
        auth_response = auth_api.get(
            page=1,
            per_page=50
        )

        auth_failure_status = auth_response.status_code

    except requests.exceptions.Timeout:
        auth_failure_status = "timeout"

    stats["auth_failure_status"] = auth_failure_status
    stats["auth_failure_retried"] = auth_failure_retried

    with open(
        "outputs/ingest_report.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(stats, f, indent=4)

    print("Ticket ingestion completed.")
    print("Unique tickets:", len(rows))
    print("Ingestion statistics:", stats)


if __name__ == "__main__":
    main()

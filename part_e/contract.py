import json

CONTRACT = {
    "reasoning": "string",
    "customer_name": "string or null",
    "product": "string or null",
    "issue_type": ["billing", "technical", "cancellation", "other"],
    "urgency": ["urgent", "normal", "low"],
    "refund_requested": "boolean",
    "amount_inr": "number or null"
}

def clean_for_prompt(text):
    return " ".join(str(text).replace("!", "").split())

def build_prompt(text, feedback=""):
    prompt = (
        "Write only valid JSON following this contract.\n"
        "CONTRACT:\n" + json.dumps(CONTRACT, indent=2) + "\n"
    )
    if feedback:
        prompt += feedback.strip() + "\n"
    return prompt + "MESSAGE: " + clean_for_prompt(text)

def parse(raw):
    try:
        result = json.loads(raw)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError("Invalid JSON") from exc

    if not isinstance(result, dict):
        raise ValueError("Response must be a JSON object")

    return result

def check(result):
    problems = []

    if not isinstance(result, dict):
        return ["Response must be a JSON object"]

    required = list(CONTRACT)
    for key in required:
        if key not in result:
            problems.append(f"Missing key: {key}")

    if problems:
        return problems

    if not isinstance(result["reasoning"], str):
        problems.append("reasoning must be a string")

    for key in ("customer_name", "product"):
        if result[key] is not None and not isinstance(result[key], str):
            problems.append(f"{key} must be a string or null")

    if result["issue_type"] not in CONTRACT["issue_type"]:
        problems.append("issue_type has an invalid value")

    if result["urgency"] not in CONTRACT["urgency"]:
        problems.append("urgency has an invalid value")

    if not isinstance(result["refund_requested"], bool):
        problems.append("refund_requested must be a boolean")

    amount = result["amount_inr"]
    if amount is not None and (
        isinstance(amount, bool) or not isinstance(amount, (int, float))
    ):
        problems.append("amount_inr must be a number or null")

    return problems

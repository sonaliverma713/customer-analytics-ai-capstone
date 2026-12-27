import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mock_llm import mock_extract
from part_e.contract import build_prompt, parse, check

def extract(ticket_id, text, max_attempts=2):
    feedback = ""
    prompt_chars = 0

    for attempt in range(1, max_attempts + 1):
        prompt = build_prompt(text, feedback)
        prompt_chars += len(prompt)

        raw = mock_extract(prompt, str(ticket_id), attempt)

        try:
            result = parse(raw)
        except ValueError as exc:
            problems = [str(exc)]
            failure_reason = "parse"
        else:
            problems = check(result)
            failure_reason = "validation"

        if not problems:
            return {
                "status": "accepted",
                "attempts": attempt,
                "failure_reason": "",
                "result": result,
                "prompt_chars": prompt_chars
            }

        if attempt < max_attempts:
            feedback = (
                "Your previous response was invalid: "
                + "; ".join(problems)
                + ". Return corrected JSON only."
            )

    return {
        "status": "rejected",
        "attempts": max_attempts,
        "failure_reason": failure_reason,
        "result": None,
        "prompt_chars": prompt_chars
    }

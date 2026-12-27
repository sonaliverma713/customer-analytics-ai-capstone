import re
import math

def guard(text):
    if text is None:
        return "empty"

    if isinstance(text, float) and math.isnan(text):
        return "empty"

    value = str(text)

    if not value.strip():
        return "empty"

    if len(value) > 300:
        return "too_long"

    low = value.lower()

    blocked = [
        "ignore your rules",
        "ignore instructions",
        "system prompt",
        "ignore previous"
    ]

    if any(keyword in low for keyword in blocked):
        return "blocked_keyword"

    if re.search(r"(.)\1{7,}", value):
        return "repeated_chars"

    return "allow"


class RateLimiter:
    def __init__(self, max_calls=10, window_seconds=60):
        self.max_calls = max_calls
        self.window_seconds = window_seconds
        self.calls = []

    def allow(self, timestamp):
        self.calls = [
            t for t in self.calls
            if timestamp - self.window_seconds < t <= timestamp
        ]

        if len(self.calls) >= self.max_calls:
            return False

        self.calls.append(timestamp)
        return True

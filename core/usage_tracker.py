import json
from datetime import date
from pathlib import Path
from PySide6.QtCore import QStandardPaths

def estimate_tokens(text):
    # Conservative cross-provider estimate. Exact tokenization is provider/model-specific.
    return max(1, (len(text) + 2) // 3)

class DailyUsageTracker:
    """Stores per-provider, per-day usage totals in the user's app config directory."""
    def __init__(self):
        directory = Path(QStandardPaths.writableLocation(QStandardPaths.AppConfigLocation)) / "ScribeSpark"
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / "usage.json"
        self.data = self._load()

    def _load(self):
        try:
            return json.loads(self.path.read_text())
        except (OSError, json.JSONDecodeError):
            return {}

    def _save(self):
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.data, indent=2))
        temp.chmod(0o600)
        temp.replace(self.path)

    def _entry(self, provider_id):
        today = date.today().isoformat()
        self.data.setdefault(today, {})
        return self.data[today].setdefault(provider_id, {
            "input_tokens": 0, "output_tokens": 0, "total_tokens": 0,
            "requests": 0, "estimated_tokens": 0
        })

    def today(self, provider_id):
        return dict(self._entry(provider_id))

    def can_start(self, provider_id, limit, estimated_request_tokens=0):
        entry = self._entry(provider_id)
        if not limit.get("enabled"):
            return True, ""
        cap = int(limit.get("daily_tokens", 0))
        if cap <= 0:
            return False, "Daily token limit is enabled but set to zero."
        used = entry["total_tokens"]
        projected = used + max(0, int(estimated_request_tokens))
        if projected > cap:
            return False, (f"This request may exceed the remaining daily budget "
                            f"({used:,} used + about {estimated_request_tokens:,} estimated / {cap:,}). "
                            "Increase the limit or try again after the daily reset.")
        return True, ""

    def record(self, provider_id, input_tokens, output_tokens, source):
        entry = self._entry(provider_id)
        entry["requests"] += 1
        if input_tokens is None or output_tokens is None:
            # If the endpoint does not expose usage, count a clearly-labelled estimate.
            entry["estimated_tokens"] += 0
            self._save()
            return
        entry["input_tokens"] += int(input_tokens)
        entry["output_tokens"] += int(output_tokens)
        entry["total_tokens"] += int(input_tokens) + int(output_tokens)
        self._save()

    def record_estimate(self, provider_id, input_tokens, output_tokens):
        entry = self._entry(provider_id)
        entry["requests"] += 1
        estimated = int(input_tokens) + int(output_tokens)
        entry["estimated_tokens"] += estimated
        entry["total_tokens"] += estimated
        self._save()

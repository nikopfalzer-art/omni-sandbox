import json
import time
from state_utils import ensure_file_path
from config import OBSERVATIONS_FILE, REQUESTS_FILE


class Memory:
    """
    Append-only event log, persisted to disk as JSONL so memory survives
    across process restarts (agent.py -> run.py) and across container
    restarts. Each line is one event: {"ts": ..., "event": "..."}
    """

    def __init__(self, path=OBSERVATIONS_FILE):
        self.path = ensure_file_path(path)
        if not self.path.exists():
            self.path.touch()

    def remember(self, event):
        record = {"ts": time.time(), "event": event}
        with open(self.path, "a") as f:
            f.write(json.dumps(record) + "\n")

    def recent(self, limit=50):
        """
        Returns the most recent `limit` events as plain strings, so
        existing code that does `"Succeeded" in memory` keeps working
        unchanged.
        """
        if not self.path.exists():
            return []

        lines = self.path.read_text().splitlines()
        events = []
        for line in lines[-limit:]:
            if not line.strip():
                continue
            try:
                events.append(json.loads(line)["event"])
            except (json.JSONDecodeError, KeyError):
                continue
        return events

    def all(self):
        return self.recent(limit=10**9)

    def remember_request(
        self,
        request
    ):
        path = ensure_file_path(REQUESTS_FILE)
        record = {"ts": time.time(), "request": request}
        with open(path, "a") as f:
            f.write(json.dumps(record) + "\n")

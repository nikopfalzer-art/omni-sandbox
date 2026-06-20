import json
import time
from pathlib import Path


class VisualMemory:

    def __init__(
        self,
        path="state/visual_observations.jsonl"
    ):
        self.path = Path(path)

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        if not self.path.exists():
            self.path.touch()

    def remember(
        self,
        symbol,
        confidence
    ):
        record = {
            "ts": time.time(),
            "symbol": symbol,
            "confidence": confidence
        }

        with open(
            self.path,
            "a"
        ) as f:

            f.write(
                json.dumps(record)
                + "\n"
            )
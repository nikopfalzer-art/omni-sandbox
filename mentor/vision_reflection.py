import json
from pathlib import Path


class VisionReflection:

    def reflect(
        self,
        path="state/visual_observations.jsonl"
    ):

        observations = []

        for line in Path(path).read_text().splitlines():

            if not line.strip():
                continue

            observations.append(
                json.loads(line)
            )

        if not observations:
            return (
                "I have not seen anything yet."
            )

        avg_confidence = (
            sum(
                o["confidence"]
                for o in observations
            )
            / len(observations)
        )

        if avg_confidence > 0.95:
            return (
                "I recognize symbols with high confidence."
            )

        if avg_confidence > 0.75:
            return (
                "I recognize many symbols, but some remain uncertain."
            )

        return (
            "My visual perception is still weak."
        )
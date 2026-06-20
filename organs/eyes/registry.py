import json

from pathlib import Path


class EyeRegistry:

    def __init__(
        self,
        models_dir="organs/eyes/models"
    ):
        self.models_dir = Path(
            models_dir
        )

    def list_models(
        self
    ):

        models = []

        for path in (
            self.models_dir.iterdir()
        ):

            config = (
                path / "config.json"
            )

            if config.exists():
                try:
                    models.append(
                        json.loads(
                            config.read_text()
                        )
                    )
                except json.JSONDecodeError:
                    continue

        return models

    def names(self):
        return [
            model["name"]
            for model in self.list_models()
        ]
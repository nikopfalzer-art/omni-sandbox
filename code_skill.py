from pathlib import Path


class CodeSkill:

    def can_handle(
        self,
        task
    ):
        return (
            "Create" in task
            and ".py" in task
            and "prints" in task
        )

    def execute(
        self,
        task
    ):

        parts = task.split()
        filename = None
        for word in parts:
            if word.endswith(
                ".py"
            ):
                filename = word
                break

        if filename is None:
            return

        output = task.split(
            "prints"
        )[-1].strip()

        Path(
            f"workspace/{filename}"
        ).write_text(
            f'print("{output}")\n'
        )

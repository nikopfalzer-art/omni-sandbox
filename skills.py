from pathlib import Path
from config import WORKSPACE_DIR


class Skill:

    def can_handle(
        self,
        task
    ):
        return False

    def execute(
        self,
        task
    ):
        pass


class HelloSkill(Skill):

    def can_handle(
        self,
        task
    ):
        return "hello.py" in task

    def execute(
        self,
        task
    ):

        Path(
            WORKSPACE_DIR / "hello.py"
        ).write_text(
            'print("hello")\n'
        )


class CatSkill(Skill):

    def can_handle(
        self,
        task
    ):
        return "cat.py" in task

    def execute(
        self,
        task
    ):

        Path(
            WORKSPACE_DIR / "cat.py"
        ).write_text(
            'print("meow")\n'
        )

class AutomationSkill(Skill):

    def can_handle(
        self,
        task
    ):
        return "automate.py" in task

    def execute(
        self,
        task
    ):

        Path(
            WORKSPACE_DIR / "automate.py"
        ).write_text(
            'print("automated")\n'
        )

class TestSkill(Skill):

    def can_handle(
        self,
        task
    ):
        return "test.py" in task

    def execute(
        self,
        task
    ):

        Path(
            WORKSPACE_DIR / "test.py"
        ).write_text(
            'print("testing")\n'
        )
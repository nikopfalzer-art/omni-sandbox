from pathlib import Path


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
            "workspace/hello.py"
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
            "workspace/cat.py"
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
            "workspace/automate.py"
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
            "workspace/test.py"
        ).write_text(
            'print("testing")\n'
        )
import json
import time
from pathlib import Path
from state_utils import ensure_file_path
from config import GOALS_DIR, GOALS_GENERATED_FILE, GOALS_COMPLETED_FILE


class GoalManager:

    def completed_goals(
        self
    ):

        if not GOALS_COMPLETED_FILE.exists():
            return set()

        return set(
            GOALS_COMPLETED_FILE.read_text().splitlines()
        )

    def next_goal(
        self
    ):

        completed = set()

        completed_file = GOALS_COMPLETED_FILE

        if completed_file.exists():

            completed = set(
                completed_file
                .read_text()
                .splitlines()
            )

        goals = sorted(
            GOALS_DIR.glob(
                "goal_*.txt"
            )
        )

        for goal_file in goals:

            goal = (
                goal_file
                .read_text()
                .strip()
            )

            if goal not in completed:

                return goal

        return None

    def current_goal(
        self
    ):
        return self.next_goal()

    def all_goal_texts(
        self
    ):
        """
        Every goal that has ever existed (pending or completed),
        used to avoid writing a duplicate when a new goal is suggested.
        """

        goals_dir = GOALS_DIR
        texts = set()

        if goals_dir.exists():
            for goal_file in goals_dir.glob("goal_*.txt"):
                texts.add(
                    goal_file.read_text().strip()
                )

        completed_file = GOALS_COMPLETED_FILE
        if completed_file.exists():
            texts.update(
                completed_file.read_text().splitlines()
            )

        return texts

    def reconcile_goals(
        self,
        task_manager
    ):

        completed = self.completed_goals()

        for goal_file in sorted(
            GOALS_DIR.glob(
                "goal_*.txt"
            )
        ):

            goal = goal_file.read_text().strip()

            if goal in completed:
                continue

            if task_manager.goal_tasks_complete(goal):
                self.complete_goal(goal)

    def add_goal(
        self,
        goal_text
    ):
        """
        Appends a new goal_NNN.txt file, unless this exact goal text
        already exists somewhere (pending or completed). Returns the
        path written, or None if it was a duplicate.
        """

        if goal_text in self.all_goal_texts():
            return None

        goals_dir = GOALS_DIR
        existing = sorted(goals_dir.glob("goal_*.txt"))

        if existing:
            last_num = int(existing[-1].stem.split("_")[1])
        else:
            last_num = 0

        goals_dir.mkdir(parents=True, exist_ok=True)
        new_path = goals_dir / f"goal_{last_num + 1:03d}.txt"
        new_path.write_text(goal_text)

        return new_path

    def remember_goal(
        self,
        goal
    ):
        record = {
            "ts": time.time(),
            "goal": goal
        }
        path = ensure_file_path(GOALS_GENERATED_FILE)
        with open(
            path,
            "a"
        ) as f:
            f.write(
                json.dumps(record)
                + "\n"
            )

    def ensure_curriculum_goal(
        self,
        curriculum,
        task_manager=None,
        domain="coding"
    ):
        """
        Tier 1: if there is no pending goal, ask the curriculum engine
        for the weakest-mastery skill and enqueue it as the next goal.

        This replaces the old fixed goal list (planner.GOAL_TASKS) as
        the source of "what to learn next" -- goals are now generated
        on demand from live mastery data rather than walked from a
        static table. Returns the goal text that was queued, or None
        if nothing pending and curriculum has no lesson to offer
        (i.e. every tracked skill in `domain` is already mastered).

        Tier 1.5 wrinkle: a curriculum goal like "Practice:
        coding.open_file" is a repeatable lesson, not a one-time
        milestone the way "Learn Python" was in Tier 0 -- a single
        success only moves mastery by MASTERY_SUCCESS_STEP, so the
        same skill can easily need several rounds of practice before
        crossing MASTERY_TARGET. add_goal()'s dedup (never write a
        goal whose text has ever existed before) was designed for the
        one-time-milestone case and would otherwise silently refuse to
        re-queue a skill that's already had one completed round,
        leaving the organism idle even though weakest_skill() still
        considers it the top priority. When the chosen lesson's goal
        text is already in completed_goals(), this re-opens it (clears
        its prior completion mark and any prior completed task for it)
        instead of trying to add a duplicate goal_NNN.txt.
        """

        if self.next_goal() is not None:
            return None

        lesson = curriculum.next_lesson(domain=domain)
        if lesson is None:
            return None

        goal_text, _tasks = lesson

        if goal_text in self.completed_goals():
            self._reopen_goal(goal_text, task_manager)
            return goal_text

        written = self.add_goal(goal_text)
        if written:
            self.remember_goal(goal_text)

        return goal_text

    def _reopen_goal(
        self,
        goal_text,
        task_manager=None
    ):
        """
        Removes goal_text from goals/completed.txt (it's append-only,
        so this means rewriting the file without that line) so
        next_goal()/current_goal() will surface it again. If a
        task_manager is given, also clears that goal's previously
        completed task from tasks/completed.txt for the same reason --
        otherwise next_task(goal) would immediately report "nothing
        left to do" for a goal that was just reopened.
        """

        if GOALS_COMPLETED_FILE.exists():
            lines = GOALS_COMPLETED_FILE.read_text().splitlines()
            remaining = [line for line in lines if line != goal_text]
            GOALS_COMPLETED_FILE.write_text(
                "\n".join(remaining) + ("\n" if remaining else "")
            )

        if task_manager is not None:
            task_manager.reopen_tasks_for_goal(goal_text)


from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE_DIR = ROOT / "state"
GOALS_DIR = ROOT / "goals"
TASKS_DIR = ROOT / "tasks"
WORKSPACE_DIR = ROOT / "workspace"
TESTS_DIR = ROOT / "tests"
LESSONS_DIR = ROOT / "lessons"
LOGS_DIR = ROOT / "logs"

OBSERVATIONS_FILE = STATE_DIR / "observations.jsonl"
REFLECTIONS_FILE = STATE_DIR / "reflections.jsonl"
GOALS_GENERATED_FILE = STATE_DIR / "goals_generated.jsonl"
REQUESTS_FILE = STATE_DIR / "requests.jsonl"
TASKS_COMPLETED_FILE = TASKS_DIR / "completed.txt"
GOALS_COMPLETED_FILE = GOALS_DIR / "completed.txt"
RUN_PY = ROOT / "run.py"

# Tier 1: skill mastery tracking
SKILLS_FILE = STATE_DIR / "skills.jsonl"

# Skill tree: dotted-path skills grouped under a domain.
# Curriculum walks this in order; mastery is looked up per leaf.
# Domains other than "coding" (e.g. "vision") are written to by other
# subsystems (run_vision_task.py) but read by the same curriculum engine.
SKILL_TREE = {
    "coding.open_file": {
        "filename": "open_file.py",
        "output": "opened",
    },
    "coding.read_file": {
        "filename": "read_file.py",
        "output": "read_ok",
    },
    "coding.write_file": {
        "filename": "write_file.py",
        "output": "written",
    },
    "coding.append_file": {
        "filename": "append_file.py",
        "output": "appended",
    },
    "coding.parse_text": {
        "filename": "parse_text.py",
        "output": "parsed",
    },
    "coding.hello": {
        "filename": "hello.py",
        "output": "hello",
    },
    "coding.cat": {
        "filename": "cat.py",
        "output": "meow",
    },
    "coding.automation": {
        "filename": "automate.py",
        "output": "automated",
    },
    "coding.testing": {
        "filename": "test.py",
        "output": "testing",
    },
    "coding.multi_file": {
        "filename": "alpha.py",
        "output": "alpha",
    },
}

# Mastery dynamics
MASTERY_SUCCESS_STEP = 0.15   # how much mastery rises per success
MASTERY_FAILURE_STEP = 0.05   # how much mastery falls per failure
MASTERY_TARGET = 0.8          # skill considered "mastered" above this
MASTERY_EMA_ALPHA = 0.3       # weight given to each new sample vs history

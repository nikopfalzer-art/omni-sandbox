import subprocess
import sys
from pathlib import Path

workspace = Path(__file__).resolve().parent.parent / "workspace"

result = subprocess.run(
    [
        sys.executable,
        str(workspace / "alpha.py")
    ],
    capture_output=True,
    text=True
)
assert (
    result.stdout.strip()
    == "alpha"
)

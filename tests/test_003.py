import subprocess

result = subprocess.run(
    [
        "python",
        "workspace/test.py"
    ],
    capture_output=True,
    text=True
)

assert (
    result.stdout.strip()
    == "testing"
)

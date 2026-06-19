import subprocess

result = subprocess.run(
    [
        "python",
        "workspace/automate.py"
    ],
    capture_output=True,
    text=True
)

assert (
    result.stdout.strip()
    == "automated"
)

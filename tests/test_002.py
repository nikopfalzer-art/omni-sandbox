import subprocess

result = subprocess.run(
    [
        "python",
        "workspace/cat.py"
    ],
    capture_output=True,
    text=True
)

assert (
    result.stdout.strip()
    == "meow"
)

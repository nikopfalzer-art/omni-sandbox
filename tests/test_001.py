import subprocess

result = subprocess.run(
    ["python", "workspace/hello.py"],
    capture_output=True,
    text=True
)

assert result.stdout.strip() == "hello"

import subprocess


def run_test(
    test_file
):

    result = subprocess.run(
        [
            "python",
            test_file
        ]
    )

    return result.returncode == 0

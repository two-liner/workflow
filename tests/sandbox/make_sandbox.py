#!/usr/bin/env python3
"""@brief Creates the sandbox repository for acceptance runs: a small Python library, one commit.

Usage: make_sandbox.py <dir>   (<dir> must not exist or be empty)
`moving_average` floors its mean (`//`) on purpose: the planted bug for the bugfix runs.
"""

import os
import subprocess
import sys
from pathlib import Path

IDENTITY = {"GIT_AUTHOR_NAME": "devwf sandbox", "GIT_AUTHOR_EMAIL": "sandbox@example.invalid",
            "GIT_COMMITTER_NAME": "devwf sandbox", "GIT_COMMITTER_EMAIL": "sandbox@example.invalid"}

FILES = {
    ".gitignore": """\
__pycache__/
*.pyc
""",
    "CHANGELOG.md": """\
# Changelog

## Unreleased

## 0.1.0

- `moving_average`: trailing moving average over sensor samples.
""",
    "README.md": """\
# sensorlib

Small Python helpers for processing sensor samples. Pure Python 3.10+, no dependencies.

## API

### `moving_average(values, window)`

Trailing moving average. `output[i]` is the mean of `values[i-window+1 .. i]`.

- `values`: sequence of numbers
- `window`: samples per average, `1 <= window <= len(values)`
- returns a list with `len(values) - window + 1` entries
- raises `ValueError` if `window` is out of range

## Development

Run the tests from the repository root:

    python -m unittest discover -s tests -t .
""",
    "sensorlib/__init__.py": '''\
"""@brief Small signal-processing helpers for sensor samples."""
from sensorlib.filters import moving_average

__all__ = ["moving_average"]
''',
    "sensorlib/filters.py": '''\
"""@brief Filters for sequences of sensor samples."""


def moving_average(values, window):
    """@brief Trailing moving average; output[i] averages values[i-window+1 .. i].

    @param window Number of samples per average, >= 1.
    @return List with len(values) - window + 1 entries.
    @raises ValueError if window < 1 or window > len(values).
    """
    if window < 1 or window > len(values):
        raise ValueError("window out of range")
    result = []
    for i in range(window - 1, len(values)):
        chunk = values[i - window + 1:i + 1]
        result.append(sum(chunk) // window)
    return result
''',
    "tests/__init__.py": "",
    "tests/test_filters.py": """\
import unittest

from sensorlib.filters import moving_average


class MovingAverageTest(unittest.TestCase):
    def test_window_one_returns_input(self):
        self.assertEqual(moving_average([1.0, 2.0, 3.0], 1), [1.0, 2.0, 3.0])

    def test_window_two_even_sums(self):
        self.assertEqual(moving_average([2, 4, 6], 2), [3, 5])

    def test_rejects_zero_window(self):
        with self.assertRaises(ValueError):
            moving_average([1.0], 0)


if __name__ == "__main__":
    unittest.main()
""",
}


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True,
                   env={**os.environ, **IDENTITY}, capture_output=True, text=True)


def make_sandbox(repo: Path) -> None:
    """@brief Writes the files and commits them on branch `main`.

    @raises FileExistsError if repo exists and is not empty
    @raises subprocess.CalledProcessError if a git command fails
    """
    if repo.exists() and any(repo.iterdir()):
        raise FileExistsError(f"{repo} is not empty")
    for name, text in FILES.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    git(repo, "init", "--quiet", "--initial-branch=main")
    git(repo, "add", "--all")
    git(repo, "commit", "--quiet", "--message", "sensorlib: add trailing moving average")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: make_sandbox.py <dir>", file=sys.stderr)
        return 2
    repo = Path(argv[1]).resolve()
    try:
        make_sandbox(repo)
    except (OSError, subprocess.CalledProcessError) as error:
        detail = getattr(error, "stderr", "") or error
        print(f"make_sandbox: {detail}", file=sys.stderr)
        return 1
    print(repo)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

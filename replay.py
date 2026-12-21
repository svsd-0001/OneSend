"""Reproduce the baseline and replay the recorded OneSend results."""

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCENES = (
    (0.0, "python3 demo.py --trace", 0.17),
    (6.4, "python3 check.py --pair", 0.16),
    (14.7, "cat verdict.py", 0.08),
    (21.5, "python3 check.py", 0.17),
)


def output(command):
    if command == "cat verdict.py":
        return (ROOT / "verdict.py").read_text(encoding="utf-8")
    _, script, *flags = command.split()
    return subprocess.check_output(
        [sys.executable, "-B", script, *flags], cwd=ROOT, text=True
    )


def replay():
    terminal = sys.stdout.isatty() and os.getenv("TERM") != "dumb"
    start = time.monotonic()

    def wait_until(seconds):
        if terminal:
            time.sleep(max(0, start + seconds - time.monotonic()))

    for at, command, spacing in SCENES:
        wait_until(at)
        if terminal:
            print("\033[2J\033[H", end="")
        print("$ ", end="", flush=True)
        for i, char in enumerate(command):
            wait_until(at + 0.12 + i * 0.042)
            print(char, end="", flush=True)
        print(flush=True)
        lines = output(command).splitlines()
        for i, line in enumerate(lines):
            wait_until(at + 0.38 + len(command) * 0.042 + i * spacing)
            print(line, flush=True)
        print(flush=True)
    wait_until(29.85)


if __name__ == "__main__":
    replay()

"""Run each KARMA test file in an isolated process and count explicit PASS lines."""

import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(path):
    binary = sys.executable if path.suffix == ".py" else "node"
    with tempfile.TemporaryDirectory() as scratch:
        env = {k: v for k, v in os.environ.items() if not k.startswith("KARMA_") or k == "KARMA_CHROMIUM"}
        env.update(
            KARMA_RANK_DB=str(Path(scratch) / "test.sqlite3"),
            TMPDIR=scratch,
            PYTHONUNBUFFERED="1",
            PYTHONDONTWRITEBYTECODE="1",
            PYTHONUTF8="1",
        )
        env.pop("PYTHONOPTIMIZE", None)
        try:
            result = subprocess.run(
                [binary, path.name],
                cwd=ROOT,
                env=env,
                encoding="utf-8",
                errors="replace",
                timeout=180,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            return path.name, 0, str(error)
        checks = sum(line.startswith("PASS ") for line in result.stdout.splitlines())
        if result.returncode or not checks:
            return path.name, checks, result.stdout or f"Exit {result.returncode} with no output"
        return path.name, checks, ""


if __name__ == "__main__":
    tests = sorted([*ROOT.glob("test_*.py"), *ROOT.glob("test_*.js")])
    total = failures = 0
    with ThreadPoolExecutor(max_workers=3) as pool:
        for name, count, error in pool.map(run, tests):
            print(f"{'FAIL' if error else 'OK'}  {name}  {count}", flush=True)
            total += count
            if error:
                print(error, flush=True)
                failures += 1
    print(f"{len(tests) - failures}/{len(tests)} suites passed. {total} PASS lines.")
    sys.exit(1 if failures or not tests else 0)

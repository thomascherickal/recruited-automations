"""Shared helper for the end-to-end tests: run a tool as a real subprocess, exactly as a reader would.

No keys, no network: every run uses the offline mock provider.
"""
import os
import subprocess
import sys

from conftest import ROOT

ENV = {**os.environ, "RECRUITED_PROVIDER": "mock", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def run(*args, cwd=ROOT):
    return subprocess.run([sys.executable, *map(str, args)], cwd=cwd, env=ENV,
                          capture_output=True, text=True, encoding="utf-8", timeout=120)

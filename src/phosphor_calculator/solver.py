# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Asking phosphor_math.worker for a worked solution, with a time limit (D27)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import phosphor_math
from phosphor_math import CalcError
from phosphor_math.steps.core import Solution

SECONDS = 12
TOO_LONG = f"That took more than {SECONDS} seconds, so P-Calc stopped. It may have no neat answer."
BROKEN = "The solver stopped unexpectedly. Nothing else was affected."


def command() -> list[str]:
    return [sys.executable, "-m", "phosphor_math.worker"]


def environment() -> dict[str, str]:
    """The worker must find the same packages this process did, however it was installed."""
    here = str(Path(phosphor_math.__file__).resolve().parent.parent)
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([here] + [p for p in sys.path if p and p != here])
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("PYTHONSTARTUP", None)
    env.pop("PYTHONHOME", None)
    return env


def request(problem: str, task: str = "auto", method: str = "", degrees: bool = True) -> bytes:
    return json.dumps({"problem": problem, "task": task, "method": method, "degrees": degrees}).encode()


def read_reply(raw: bytes) -> Solution:
    """The worker's answer as a Solution, or CalcError with its reason."""
    try:
        reply = json.loads(raw.decode("utf-8"))
        if reply["ok"]:
            return Solution.from_dict(reply["solution"])
        message = str(reply["error"])
    except (ValueError, KeyError, TypeError):
        raise CalcError(BROKEN) from None
    raise CalcError(message)


def solve_and_wait(problem: str, task: str = "auto", method: str = "", degrees: bool = True) -> Solution:
    """For the command line and the Phosphor link. The window uses QProcess, so it never waits."""
    try:
        done = subprocess.run(command(), input=request(problem, task, method, degrees), capture_output=True,
                              timeout=SECONDS, env=environment(), cwd="/", check=False)
    except subprocess.TimeoutExpired:
        raise CalcError(TOO_LONG) from None
    except OSError:
        raise CalcError(BROKEN) from None
    return read_reply(done.stdout)

# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Worked solutions in a process of their own.

    python -m phosphor_math.worker  < request.json  > answer.json

Some problems send any algebra system off for minutes or gigabytes. In its own process one
can be stopped without the window freezing or the calculator losing anything (D27): the
caller kills it after a few seconds, and here a limit on memory and processor time makes
sure it ends even if the caller is gone. It reads one JSON object from standard input and
writes one to standard output. It opens no files and no connections.
"""

from __future__ import annotations

import json
import sys

MEMORY = 1536 * 1024 * 1024
SECONDS = 30


def answer(request: dict) -> dict:
    from .basic import CalcError
    from .steps import solve

    try:
        sol = solve(str(request.get("problem", "")), str(request.get("task", "auto")), str(request.get("method", "")),
                    bool(request.get("degrees", True)))
        return {"ok": True, "solution": sol.to_dict()}
    except CalcError as err:
        return {"ok": False, "error": err.message}
    except MemoryError:
        return {"ok": False, "error": "That problem is too big for worked steps."}


def main() -> int:
    try:
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (MEMORY, MEMORY))
        resource.setrlimit(resource.RLIMIT_CPU, (SECONDS, SECONDS))
    except (ImportError, ValueError, OSError):
        pass
    try:
        request = json.loads(sys.stdin.read(20000))
    except ValueError:
        request = None
    reply = answer(request) if isinstance(request, dict) else {"ok": False, "error": "Not a request."}
    sys.stdout.write(json.dumps(reply))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

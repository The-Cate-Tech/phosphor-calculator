# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""What the calculator remembers between runs, and where.

Two small JSON files, both under the user's own home and nowhere else:

    settings   $XDG_CONFIG_HOME/phosphor-calculator/settings.json   (~/.config/...)
    history    $XDG_DATA_HOME/phosphor-calculator/history.json      (~/.local/share/...)

Loading is tolerant: a missing, damaged or newer file gives defaults instead of a crash,
and unknown keys are kept out. Saving is atomic (a temporary file, then a rename), so a
power cut leaves the old file or the new one, never half of one.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

NAME = "phosphor-calculator"
HISTORY_LIMIT = 200          # lines kept on the tape
EXACT_TEXT_LIMIT = 400       # an exact value longer than this is not written to disk

DEFAULTS = {
    "keep_history": True,     # write the tape to disk (D9)
    "group_digits": True,     # show 1,000 instead of 1000
    "scientific_open": False, # the arrow's state; used from 0.2 (D10)
    "geometry": "",
}


def config_dir() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / NAME


def data_dir() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / NAME


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write(path: Path, data: dict) -> bool:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def load_settings() -> dict:
    raw = _read(config_dir() / "settings.json")
    out = dict(DEFAULTS)
    for key, default in DEFAULTS.items():
        if isinstance(raw.get(key), type(default)):
            out[key] = raw[key]
    return out


def save_settings(settings: dict) -> bool:
    return _write(config_dir() / "settings.json", {k: settings.get(k, v) for k, v in DEFAULTS.items()})


def _to_text(value: Fraction) -> str:
    if value.numerator.bit_length() + value.denominator.bit_length() > EXACT_TEXT_LIMIT * 4:
        return "?" * (EXACT_TEXT_LIMIT + 1)      # too long to keep, and Python can't print it (D23)
    return f"{value.numerator}/{value.denominator}"


def _from_text(text) -> Fraction | None:
    if not isinstance(text, str) or len(text) > EXACT_TEXT_LIMIT + 2:
        return None
    num, _, den = text.partition("/")
    try:
        return Fraction(int(num), int(den or "1"))
    except (ValueError, ZeroDivisionError):
        return None


@dataclass
class Line:
    """One line of the tape: what was typed and what it came to, exactly."""
    expr: str
    value: Fraction


@dataclass
class Tape:
    lines: list[Line] = field(default_factory=list)
    memory: Fraction | None = None


def load_tape() -> Tape:
    raw = _read(data_dir() / "history.json")
    tape = Tape()
    for item in raw.get("lines", []) if isinstance(raw.get("lines"), list) else []:
        if not isinstance(item, dict) or not isinstance(item.get("expr"), str):
            continue
        value = _from_text(item.get("value"))
        if value is not None and len(item["expr"]) <= 2000:
            tape.lines.append(Line(item["expr"], value))
    tape.lines = tape.lines[-HISTORY_LIMIT:]
    tape.memory = _from_text(raw.get("memory"))
    return tape


def save_tape(tape: Tape) -> bool:
    lines = [{"expr": ln.expr, "value": _to_text(ln.value)} for ln in tape.lines[-HISTORY_LIMIT:]
             if len(_to_text(ln.value)) <= EXACT_TEXT_LIMIT]
    data: dict = {"version": 1, "lines": lines}
    if tape.memory is not None and len(_to_text(tape.memory)) <= EXACT_TEXT_LIMIT:
        data["memory"] = _to_text(tape.memory)
    return _write(data_dir() / "history.json", data)


def forget_tape() -> None:
    """Remove the history file itself (Clear history, or turning 'keep history' off)."""
    try:
        (data_dir() / "history.json").unlink()
    except OSError:
        pass

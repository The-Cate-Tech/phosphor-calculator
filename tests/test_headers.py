# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Every source file carries its licence and copyright lines (the brief's rule)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUFFIXES = {".py", ".sh", ".toml", ".desktop", ".xml", ".svg", ".yml", ".yaml"}
SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", "build", "dist"}


def _files():
    for path in ROOT.rglob("*"):
        if path.is_file() and path.suffix in SUFFIXES and not (set(path.relative_to(ROOT).parts) & SKIP_DIRS) \
                and not any(p.endswith(".egg-info") for p in path.parts):
            yield path


def test_spdx_and_copyright_at_the_top():
    missing = []
    for path in _files():
        head = "\n".join(path.read_text(errors="ignore").splitlines()[:8])
        if path.suffix == ".svg":
            ok = "Copyright (C) 2026 Dennis Godowsky" in path.read_text()
        else:
            ok = "SPDX-License-Identifier: GPL-3.0-or-later" in head and "Copyright (C) 2026 Dennis Godowsky" in head
        if not ok:
            missing.append(str(path.relative_to(ROOT)))
    assert not missing, missing

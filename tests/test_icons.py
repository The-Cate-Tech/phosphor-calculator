# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_every_icon_name_in_the_source_exists(app):
    import qtawesome as qta

    names = set()
    for f in (ROOT / "src").rglob("*.py"):
        names |= set(re.findall(r'"(ph\.[a-z0-9-]+)"', f.read_text()))
    assert names, "expected to find icon names"
    bad = []
    for n in sorted(names):
        try:
            qta.icon(n)
        except Exception:
            bad.append(n)
    assert not bad, f"unknown Phosphor icon names: {bad}"


def test_icon_helper_survives_a_bad_name(app):
    from phosphor_calculator.ui.icons import icon
    assert icon("ph.this-icon-does-not-exist").isNull()

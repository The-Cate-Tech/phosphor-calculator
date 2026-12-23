# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
import json

from phosphor_calculator.__main__ import main


def test_terminal(capsys):
    assert main(["0.1 + 0.2"]) == 0 and capsys.readouterr().out == "0.3\n"
    assert main(["-5+3"]) == 0 and capsys.readouterr().out == "-2\n"
    assert main(["1/0"]) == 1 and "divide by zero" in capsys.readouterr().err
    assert main(["--steps", "2x + 3 = 11"]) == 0 and "x = 4" in capsys.readouterr().out
    assert main(["--nope"]) == 2
    capsys.readouterr()
    assert main(["--version"]) == 0 and "By Dennis Godowsky, a.k.a. Cate-Tech" in capsys.readouterr().out
    assert main(["--tool-schema"]) == 0 and len(json.loads(capsys.readouterr().out)) == 2


def test_no_desktop_is_a_sentence_not_a_crash(monkeypatch, capsys):
    from phosphor_calculator.ui.app import run
    for name in ("DISPLAY", "WAYLAND_DISPLAY", "QT_QPA_PLATFORM"):
        monkeypatch.delenv(name, raising=False)
    assert run(["x"]) == 1 and "No desktop" in capsys.readouterr().err

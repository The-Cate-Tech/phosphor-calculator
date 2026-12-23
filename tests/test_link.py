# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The Phosphor link: off by default, owner-only, and the engine's numbers, not a model's."""

import json
import os
import socket
import stat
import tempfile
from pathlib import Path

import pytest

from phosphor_calculator import link


@pytest.fixture
def runtime(monkeypatch):
    with tempfile.TemporaryDirectory(prefix="pc", dir="/tmp") as d:      # a socket's path has to be short
        monkeypatch.setenv("XDG_RUNTIME_DIR", d)
        yield Path(d)


def test_off_by_default(window, runtime):
    assert window.link is None and not window.act_link.isChecked() and not list(runtime.iterdir())


def test_switch_on_ask_switch_off(window, runtime):
    window.act_link.trigger()
    path = runtime / "phosphor-calculator.sock"
    assert window.act_link.isChecked(), window.below.text()
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    assert json.loads(link.send('{"cmd":"ping"}')) == {"ok": True, "data": "pong"}
    reply = json.loads(link.send('{"cmd":"calculate","expression":"0.1 + 0.2"}'))
    assert reply == {"ok": True, "data": {"result": "0.3", "exact": True}}
    reply = json.loads(link.send('{"cmd":"worked_solution","problem":"2x + 3 = 11"}'))
    assert "x = 4" in reply["data"]["text"] and reply["data"]["has_steps"]
    window.act_link.trigger()
    assert not path.exists() and not window.act_link.isChecked()


def test_a_second_window_and_a_leftover_file(runtime):
    a, b = link.Link(), link.Link()
    assert a.start() == ""
    assert "Another" in b.start()
    a.stop()
    s = socket.socket(socket.AF_UNIX)
    s.bind(str(runtime / "phosphor-calculator.sock"))       # what a crash leaves behind
    s.close()
    assert b.start() == ""
    b.stop()


def test_the_flatpak_uses_its_own_folder_and_is_found_from_outside(runtime, monkeypatch):
    from phosphor_calculator import APP_ID
    monkeypatch.setenv("FLATPAK_ID", APP_ID)
    a = link.Link()
    assert "private folder" in a.start()
    (runtime / "app" / APP_ID).mkdir(parents=True)
    assert a.start() == ""
    monkeypatch.delenv("FLATPAK_ID")
    assert json.loads(link.send('{"cmd":"ping"}'))["ok"]
    a.stop()


def test_nonsense_gets_an_error_not_a_crash(runtime):
    a = link.Link()
    a.start()
    for text in ("nonsense", "[]", "5", '{"cmd":"rm"}', '{"cmd":"calculate"}', '{"cmd":"calculate","expression":"1/0"}',
                 '{"cmd":"calculate","expression":"__import__(\'os\')"}', '{"cmd":"worked_solution"}'):
        reply = json.loads(link.send(text))
        assert reply["ok"] is False and reply["error"], text
    assert json.loads(link.send('{"cmd":"ping"}'))["ok"]
    a.stop()


def test_the_tools_match_the_commands():
    for tool in link.TOOLS:
        f = tool["function"]
        need = f["parameters"]["required"][0]
        reply = link.handle({"cmd": f["name"], need: "2+2"})
        assert reply["ok"], reply
    assert "history" not in json.dumps(link.TOOLS)

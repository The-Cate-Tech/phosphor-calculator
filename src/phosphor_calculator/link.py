# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Letting Phosphor (or any local model that calls tools) use the calculator. Off by default.

The suite's link: one JSON request per line over `$XDG_RUNTIME_DIR/phosphor-calculator.sock`
(the Flatpak: `$XDG_RUNTIME_DIR/app/io.github.the_cate_tech.PhosphorCalculator/`, same name),
a socket file on this computer that only its owner can open (0600). It is an AF_UNIX socket:
it has no address, no port, and nothing on any network can reach it (docs/PRIVACY.md, D28).

This is the rule "the model never computes" the other way round: the model asks, the engine
answers. The link can work things out. It can't see the history, the memory or what is on
the display, and it can't type into the calculator.
"""

from __future__ import annotations

import json
import os
import socket
import stat
import threading
from pathlib import Path

from phosphor_math import CalcError, as_fraction_text, evaluate_scientific, plain_number

from . import APP_ID, __version__, solver

MAX_REQUEST = 8192
MAX_CLIENTS = 4

TOOLS = [
    {"type": "function", "function": {
        "name": "calculate",
        "description": "Work out a sum exactly. Use this for every calculation instead of doing arithmetic yourself. "
                       "Understands + - * / ^ % ( ) sqrt() sin() cos() tan() asin() acos() atan() ln() log() exp() "
                       "abs() pi and factorials (5!). Percent works like a pocket calculator: 100 + 10% is 110.",
        "parameters": {"type": "object", "properties": {
            "expression": {"type": "string", "description": "The sum, for example (19.99 + 4.50) * 2 + 8.25%"},
            "degrees": {"type": "boolean", "description": "Angles in degrees (default) or radians"}},
            "required": ["expression"]}}},
    {"type": "function", "function": {
        "name": "worked_solution",
        "description": "Solve a problem and return numbered steps, each checked by a maths engine. Handles arithmetic, "
                       "linear and quadratic equations, two equations with two unknowns, derivatives and integrals. "
                       "Quote the steps and the answer as given; do not change the numbers.",
        "parameters": {"type": "object", "properties": {
            "problem": {"type": "string", "description": "For example 2x + 3 = 11, or 2x + 3y = 12; x - y = 1"},
            "task": {"type": "string", "enum": ["auto", "derivative", "integral"]},
            "method": {"type": "string", "enum": ["", "roots", "factor", "formula", "square"],
                       "description": "For quadratics only"}},
            "required": ["problem"]}}},
]


def socket_path() -> Path | None:
    """Where this copy listens. The Flatpak can only share the folder Flatpak made for it."""
    base = os.environ.get("XDG_RUNTIME_DIR")
    if not base or not os.path.isdir(base):
        return None
    folder = Path(base)
    if os.environ.get("FLATPAK_ID"):
        folder = folder / "app" / APP_ID
        if not folder.is_dir():
            return None
    return folder / "phosphor-calculator.sock"


def find_running() -> Path | None:
    """The socket of a running copy, whichever package it came from."""
    path = socket_path()
    if path is None:
        return None
    flatpak = Path(os.environ["XDG_RUNTIME_DIR"], "app", APP_ID, path.name)
    return next((p for p in (path, flatpak) if p.exists()), None)


def handle(request) -> dict:
    """One request in, one reply out. Never raises."""
    try:
        if not isinstance(request, dict):
            raise CalcError("Send one JSON object per line.")
        cmd = request.get("cmd")
        if cmd == "ping":
            return {"ok": True, "data": "pong"}
        if cmd == "version":
            return {"ok": True, "data": __version__}
        if cmd == "list_tools":
            return {"ok": True, "data": TOOLS}
        if cmd == "calculate":
            r = evaluate_scientific(request.get("expression"), degrees=request.get("degrees", True) is not False)
            data = {"result": plain_number(r.value), "exact": r.exact}
            fraction = as_fraction_text(r.value) if r.exact else ""
            if fraction:
                data["fraction"] = fraction.replace("\u2212", "-")
            return {"ok": True, "data": data}
        if cmd == "worked_solution":
            sol = solver.solve_and_wait(str(request.get("problem", "")), str(request.get("task") or "auto"),
                                        str(request.get("method") or ""), request.get("degrees", True) is not False)
            return {"ok": True, "data": {"text": sol.to_text(), "has_steps": sol.level == "steps", "kind": sol.kind}}
        raise CalcError("Unknown command. Try list_tools.")
    except CalcError as err:
        return {"ok": False, "error": err.message}


class Link:
    """The listening side. start() and stop() are called from the window's switch."""

    def __init__(self):
        self._sock: socket.socket | None = None
        self._path: Path | None = None
        self._slots = threading.BoundedSemaphore(MAX_CLIENTS)

    @property
    def running(self) -> bool:
        return self._sock is not None

    def start(self) -> str:
        """Returns "" when it is listening, or the reason it isn't."""
        if self.running:
            return ""
        path = socket_path()
        if path is None:
            return "This session has no private folder for the link (XDG_RUNTIME_DIR)."
        try:
            if path.exists():
                if not stat.S_ISSOCK(path.lstat().st_mode):
                    return f"Something else is using {path.name}."
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as probe:
                    probe.settimeout(0.5)
                    try:
                        probe.connect(str(path))
                        return "Another P-Calc window already has the link."
                    except OSError:
                        path.unlink()                  # left behind by a crash
            sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            old = os.umask(0o177)
            try:
                sock.bind(str(path))
            finally:
                os.umask(old)
            os.chmod(path, 0o600)
            sock.listen(MAX_CLIENTS)
        except OSError as err:
            return f"The link could not start: {err.strerror or err}."
        self._sock, self._path = sock, path
        threading.Thread(target=self._accept, args=(sock,), daemon=True).start()
        return ""

    def stop(self) -> None:
        sock, path, self._sock, self._path = self._sock, self._path, None, None
        if sock is None:
            return
        try:
            sock.shutdown(socket.SHUT_RDWR)          # wakes the thread waiting in accept()
        except OSError:
            pass
        sock.close()
        try:
            path.unlink()
        except OSError:
            pass

    def _accept(self, sock) -> None:
        while True:
            try:
                conn, _ = sock.accept()
            except OSError:
                return
            if not self._slots.acquire(blocking=False):
                conn.close()
                continue
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn) -> None:
        try:
            with conn:
                conn.settimeout(60)
                buffer = b""
                while True:
                    chunk = conn.recv(4096)
                    if not chunk:
                        return
                    buffer += chunk
                    while b"\n" in buffer:
                        line, buffer = buffer.split(b"\n", 1)
                        if not line.strip():
                            continue
                        try:
                            request = json.loads(line)
                        except (ValueError, RecursionError):
                            request = None
                        conn.sendall(json.dumps(handle(request), ensure_ascii=False).encode() + b"\n")
                    if len(buffer) > MAX_REQUEST:
                        return
        except OSError:
            pass
        finally:
            self._slots.release()


def send(text: str) -> str:
    """`--cmd`: one request to a running calculator, for trying the link from a terminal."""
    path = find_running()
    if path is None:
        raise OSError("The link is off. Switch on Menu > Let Phosphor use P-Calc.")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.settimeout(30)
        s.connect(str(path))
        s.sendall(text.strip().encode() + b"\n")
        out = b""
        while not out.endswith(b"\n"):
            part = s.recv(65536)
            if not part:
                break
            out += part
    return out.decode().strip()

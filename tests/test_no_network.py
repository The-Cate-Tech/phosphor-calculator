# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""No telemetry, no update checks, no network code (the brief's rule).

One file may import `socket`: link.py, for the Phosphor link. It is held to AF_UNIX, a socket
FILE that only its owner can open and no network can reach (docs/PRIVACY.md, D28).
"""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANNED = {
    "socket", "ssl", "http", "urllib", "urllib3", "requests", "httpx", "aiohttp", "ftplib",
    "smtplib", "poplib", "imaplib", "telnetlib", "xmlrpc", "websocket", "websockets",
    "asyncio", "socketserver", "selectors", "webbrowser", "nntplib",
}
BANNED_QT = {"QtNetwork", "QtWebSockets", "QtWebEngineCore", "QtWebEngineWidgets", "QtWebChannel",
             "QtNetworkAuth", "QtBluetooth", "QtNfc", "QtRemoteObjects", "QtPositioning"}
ALLOWED = {"src/phosphor_calculator/link.py"}


def _imports(path: Path):
    tree = ast.parse(path.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                yield a.name
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                continue        # an import from inside the project is not a network import
            mod = node.module or ""
            yield mod
            for a in node.names:
                yield f"{mod}.{a.name}" if mod else a.name


def test_source_imports_no_networking():
    bad = []
    for path in list((ROOT / "src").rglob("*.py")) + list((ROOT / "scripts").glob("*.py")):
        rel = str(path.relative_to(ROOT))
        if rel in ALLOWED:
            continue
        for name in _imports(path):
            parts = set(name.split("."))
            if parts & BANNED or parts & BANNED_QT:
                bad.append(f"{rel}: {name}")
    assert not bad, bad


def test_the_link_can_only_make_a_socket_file():
    text = (ROOT / "src/phosphor_calculator/link.py").read_text()
    imports = {n for n in _imports(ROOT / "src/phosphor_calculator/link.py") if set(n.split(".")) & BANNED}
    assert imports == {"socket"}
    code = re.sub(r'""".*?"""', "", text, flags=re.S)
    assert "AF_INET" not in code and "create_connection" not in code and "create_server" not in code
    assert len(re.findall(r"socket\.socket\(", code)) == len(re.findall(r"socket\.socket\(socket\.AF_UNIX", code)) > 0


def test_dependencies_are_the_ones_we_read():
    text = (ROOT / "pyproject.toml").read_text()
    block = re.search(r"^dependencies = \[(.*?)^\]", text, re.S | re.M).group(1)
    deps = re.findall(r'^\s*"([A-Za-z0-9_-]+)', block, re.M)
    assert sorted(d.lower() for d in deps) == ["mpmath", "pyside6-essentials", "qtawesome", "sympy"]
    listed = (ROOT / "THIRD-PARTY.md").read_text().lower()
    assert all(d.lower() in listed for d in deps)


def test_the_engine_is_shareable():
    """phosphor_math is shared with other suite apps: no Qt, and SymPy only where steps are made."""
    allowed = {"__future__", "fractions", "math", "dataclasses", "html", "re", "json", "sys", "resource", "typing"}
    for path in (ROOT / "src" / "phosphor_math").rglob("*.py"):
        extra = {"sympy"} if "steps" in path.parts else {"mpmath"} if path.name == "scientific.py" else set()
        for name in _imports(path):
            assert name.split(".")[0] in allowed | extra, f"{path.name}: {name}"

# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""No telemetry, no update checks, no network code (the brief's rule).

Step 5 will add ONE module that may talk to a model over loopback; it goes in ALLOWED with
its reason in docs/PRIVACY.md. Until then the list is empty and nothing may import these.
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
ALLOWED: set[str] = set()   # relative paths under src/ that may import networking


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


def test_dependencies_are_only_qt_and_icons():
    import tomllib
    data = tomllib.loads((ROOT / "pyproject.toml").read_text())
    deps = [re.match(r"[A-Za-z0-9_.-]+", d).group(0) for d in data["project"]["dependencies"]]
    assert sorted(d.lower() for d in deps) == ["pyside6-essentials", "qtawesome"]


def test_basic_engine_is_standard_library_only():
    """phosphor_math is shared with other suite apps: it must not pull in Qt or anything else."""
    allowed = {"__future__", "fractions", "hashlib", "phosphor_math"}
    for path in (ROOT / "src" / "phosphor_math").glob("*.py"):
        for name in _imports(path):
            assert name.split(".")[0] in allowed or name.startswith("."), f"{path.name}: {name}"

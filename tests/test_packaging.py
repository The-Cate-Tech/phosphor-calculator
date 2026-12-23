# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The pieces a package is made from agree with each other."""

import re
import subprocess
from pathlib import Path

from phosphor_calculator import APP_ID, __version__

ROOT = Path(__file__).resolve().parent.parent


def test_version_is_the_same_everywhere():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert f'version = "{__version__}"' in pyproject
    import phosphor_math
    assert phosphor_math.__version__ == __version__
    assert f"## {__version__}" in (ROOT / "CHANGELOG.md").read_text()
    meta = (ROOT / "data" / f"{APP_ID}.metainfo.xml").read_text()
    assert meta.index("<release ") == meta.index(f'<release version="{__version__}"')
    assert re.search(rf"^Version:\s+{re.escape(__version__)}$", (ROOT / "packaging/rpm/phosphor-calculator.spec").read_text(), re.M)
    assert f"pkgver={__version__}\n" in (ROOT / "packaging/arch/PKGBUILD").read_text()


def test_desktop_file():
    text = (ROOT / "data" / f"{APP_ID}.desktop").read_text()
    for line in ("Exec=phosphor-calculator", f"Icon={APP_ID}", "Terminal=false",
                 "StartupWMClass=phosphor-calculator", "Type=Application", "Name=Phosphor Calculator"):
        assert line in text, line
    assert re.search(r"^Categories=.*Calculator;", text, re.M)


def test_metainfo_is_flathub_shaped():
    text = (ROOT / "data" / f"{APP_ID}.metainfo.xml").read_text()
    for part in (f"<id>{APP_ID}</id>", "<project_license>GPL-3.0-or-later</project_license>",
                 "<metadata_license>", f'<launchable type="desktop-id">{APP_ID}.desktop</launchable>',
                 "<content_rating", "<developer"):
        assert part in text, part


def test_install_script_is_valid_bash_and_never_sudo():
    assert subprocess.run(["bash", "-n", str(ROOT / "install.sh")]).returncode == 0
    text = (ROOT / "install.sh").read_text()
    assert not re.search(r"^\s*sudo\s", text, re.M)
    for line in re.findall(r"^.*\brm -.*$", text, re.M):        # an empty path can never reach rm
        assert "${" in line and all(v.endswith(":?") for v in re.findall(r"\$\{(\w+[^}]*)\}", line)), line
    assert "phosphor-calculator" in text


def test_required_repo_files_exist():
    for name in ("LICENSE", "README.md", "CHANGELOG.md", "CONTRIBUTING.md", "THIRD-PARTY.md", "TRADEMARKS.md",
                 "pyproject.toml", "install.sh", "docs/DECISIONS.md", "docs/TESTING.md", "docs/PRIVACY.md",
                 "docs/LICENSING.md", "docs/ROADMAP.md", "licenses/Inter-OFL-1.1.txt",
                 "licenses/Phosphor-Icons-MIT.txt", "licenses/QtAwesome-MIT.txt", "licenses/QtPy-MIT.txt", "licenses/SymPy-BSD-3-Clause.txt",
                 "licenses/mpmath-BSD-3-Clause.txt", "licenses/packaging-BSD-2-Clause.txt",
                 "licenses/qt/ATTRIBUTIONS.txt", "licenses/qt/LICENSES/LGPL-3.0-only.txt", "licenses/python/LICENSE.cpython.txt"):
        assert (ROOT / name).exists(), name


def test_the_listing_fits_the_store():
    """GNOME Software's own limits (phosphor-packages/STANDARDS.md)."""
    text = (ROOT / "data" / f"{APP_ID}.metainfo.xml").read_text()
    summary = re.search(r"<summary>(.*?)</summary>", text).group(1)
    assert len(summary) <= 35 and not summary.endswith(".") and not summary.startswith(("A ", "The ")), summary
    assert "calculator" not in summary.lower()
    for path in re.findall(r"/main/(docs/images/[\w.-]+)</image>", text):
        assert (ROOT / path).is_file(), path
    for caption in re.findall(r"<caption>(.*?)</caption>", text):
        assert not caption.endswith("."), caption
    assert "#8ff0b5" in text and "#17613c" in text


def test_every_package_pins_the_same_files():
    wanted = set(re.findall(r"sha256:([0-9a-f]{64})", (ROOT / "packaging/bundle-requirements.txt").read_text()))
    manifest = (ROOT / f"build-aux/flatpak/{APP_ID}.yml").read_text()
    assert len(wanted) == 7 and wanted <= set(re.findall(r"sha256: ([0-9a-f]{64})", manifest))
    pins = dict(re.findall(r'^(\w+)="([^"]*)"', (ROOT / "scripts/pins.sh").read_text(), re.M))
    assert f"PySide6-Essentials=={pins['QT_VERSION']}" in (ROOT / "packaging/bundle-requirements.txt").read_text()
    assert f"Qt {pins['QT_VERSION']} " in (ROOT / "licenses/qt/ATTRIBUTIONS.txt").read_text()[:80]
    assert f"CPython {pins['PY_FULL']} " in (ROOT / "licenses/python/README.txt").read_text()[:80]
    spec = (ROOT / "packaging/rpm/phosphor-calculator.spec").read_text()
    assert f"bundled(python3) = {pins['PY_FULL']}" in spec and f"bundled(qt6-qtbase) = {pins['QT_VERSION']}" in spec


def test_the_flatpak_asks_for_nothing_but_a_window():
    manifest = (ROOT / f"build-aux/flatpak/{APP_ID}.yml").read_text()
    args = manifest.split("finish-args:")[1].split("cleanup:")[0]
    assert re.findall(r"- (--\S+)", args) == ["--socket=wayland", "--socket=fallback-x11", "--share=ipc", "--device=dri"]

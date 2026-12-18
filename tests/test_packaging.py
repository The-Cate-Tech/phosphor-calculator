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
    meta = (ROOT / "packaging" / f"{APP_ID}.metainfo.xml").read_text()
    assert f'version="{__version__}"' in meta


def test_desktop_file():
    text = (ROOT / "data" / "phosphor-calculator.desktop").read_text()
    for line in ("Exec=phosphor-calculator", "Icon=phosphor-calculator", "Terminal=false",
                 "StartupWMClass=phosphor-calculator", "Type=Application", "Name=Phosphor Calculator"):
        assert line in text, line
    assert re.search(r"^Categories=.*Calculator;", text, re.M)


def test_metainfo_is_flathub_shaped():
    text = (ROOT / "packaging" / f"{APP_ID}.metainfo.xml").read_text()
    for part in (f"<id>{APP_ID}</id>", "<project_license>GPL-3.0-or-later</project_license>",
                 "<metadata_license>", f'<launchable type="desktop-id">{APP_ID}.desktop</launchable>',
                 "<content_rating", "<developer"):
        assert part in text, part


def test_install_script_is_valid_bash_and_never_sudo():
    assert subprocess.run(["bash", "-n", str(ROOT / "install.sh")]).returncode == 0
    text = (ROOT / "install.sh").read_text()
    assert not re.search(r"^\s*sudo\s", text, re.M)
    assert "phosphor-calculator" in text


def test_required_repo_files_exist():
    for name in ("LICENSE", "README.md", "CHANGELOG.md", "CONTRIBUTING.md", "THIRD-PARTY.md", "TRADEMARKS.md",
                 "pyproject.toml", "install.sh", "docs/DECISIONS.md", "docs/TESTING.md", "docs/PRIVACY.md",
                 "docs/LICENSING.md", "docs/ROADMAP.md", "licenses/Inter-OFL-1.1.txt",
                 "licenses/Phosphor-Icons-MIT.txt", "licenses/QtAwesome-MIT.txt", "licenses/QtPy-MIT.txt"):
        assert (ROOT / name).exists(), name

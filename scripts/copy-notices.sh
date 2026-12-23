#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# The licences and notices of everything in a package, and where the source is:
#   scripts/copy-notices.sh DOC_FOLDER [--with-python]
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$SRC/scripts/pins.sh"
D="$1"; mkdir -p "$D/licenses"
cp "$SRC/LICENSE" "$SRC/THIRD-PARTY.md" "$SRC/TRADEMARKS.md" "$D/"
cp "$SRC"/licenses/*.txt "$D/licenses/"
cp -r "$SRC/licenses/qt" "$D/licenses/"
if [ "${2:-}" = --with-python ]; then cp -r "$SRC/licenses/python" "$D/licenses/"; fi
cat > "$D/SOURCES.txt" <<TXT
Phosphor Calculator $(app_version "$SRC"): where the source of everything in this package is.

Phosphor Calculator (GPL-3.0-or-later)
  https://github.com/The-Cate-Tech/phosphor-calculator/tree/v$(app_version "$SRC")
Qt $QT_VERSION (LGPL-3.0-only; the libraries are separate .so files, so you can put in your own build)
  https://download.qt.io/archive/qt/${QT_VERSION%.*}/$QT_VERSION/submodules/
Qt for Python $QT_VERSION: PySide6 and shiboken6 (LGPL-3.0-only)
  https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v$QT_VERSION
ICU (Unicode-3.0), inside the PySide6 wheel
  https://github.com/unicode-org/icu/releases
SymPy and mpmath (BSD-3-Clause), QtAwesome with the Phosphor Icons font, QtPy (MIT), packaging (BSD-2-Clause)
  https://pypi.org/ at the versions in packaging/bundle-requirements.txt
CPython $PY_FULL and the libraries compiled into it, in the RPM and the AppImage only
  https://github.com/astral-sh/python-build-standalone/releases/tag/$PBS_RELEASE

Written offer: for three years from the date of this release, Dennis Godowsky will provide the
complete corresponding source code of the LGPL parts above, for no more than the cost of
providing it, to anyone who asks at https://github.com/The-Cate-Tech/phosphor-calculator/issues
TXT

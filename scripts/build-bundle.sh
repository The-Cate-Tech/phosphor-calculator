#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# Build the one self-contained folder that both the RPM and the AppImage carry (DECISIONS D31):
#   DEST/bin/phosphor-calculator   the launcher
#   DEST/python/                   CPython, Qt (PySide6), SymPy, mpmath, QtAwesome and the app
#   DEST/doc/                      licences, notices, SOURCES.txt
#
#   scripts/build-bundle.sh DEST          DEST must not exist yet
#
# Works offline from vendor/ (scripts/fetch-vendor.sh fills it). Needs bash, python3 and readelf.
# BUNDLE_XCB_CURSOR=1 also carries this machine's libxcb-cursor (the AppImage does; the RPM asks
# dnf for it).
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$SRC/scripts/pins.sh"
[ $# -eq 1 ] || die "usage: scripts/build-bundle.sh DEST"
[ ! -e "$1" ] || die "$1 already exists; give a new folder"
V="$SRC/vendor"
[ -d "$V/wheels" ] || die "vendor/ is missing: run scripts/fetch-vendor.sh first"
command -v readelf >/dev/null || die "readelf is missing (binutils)"
mkdir -p "$1"; D="$(cd "$1" && pwd)"

say "Phosphor Calculator $(app_version "$SRC"): CPython $PY_FULL"
echo "$PBS_SHA_INSTALL  $V/$PY_INSTALL" | sha256sum -c --quiet -
tar xzf "$V/$PY_INSTALL" -C "$D"
PYBIN="$D/python/bin/python3"
SP="$D/python/lib/python$PY/site-packages"

say "Python packages (hash-checked again) and the calculator"
PIP_ROOT_USER_ACTION=ignore "$PYBIN" -I -m pip install --quiet --no-cache-dir --disable-pip-version-check \
    --break-system-packages --no-compile --no-index --find-links "$V/wheels" --no-deps --require-hashes \
    -r "$SRC/packaging/bundle-requirements.txt"
cp -r "$SRC/src/phosphor_calculator" "$SRC/src/phosphor_math" "$SP/"
got_qt="$("$PYBIN" -I -c 'from PySide6.QtCore import qVersion; print(qVersion())')"
[ "$got_qt" = "$QT_VERSION" ] || die "PySide6 brought Qt $got_qt, scripts/pins.sh says $QT_VERSION"

say "Licences and notices"
"$SRC/scripts/copy-notices.sh" "$D/doc" --with-python
if [ "${BUNDLE_XCB_CURSOR:-0}" = 1 ]; then
    cursor=""; lic=""
    for c in /usr/lib64/libxcb-cursor.so.0 /usr/lib/x86_64-linux-gnu/libxcb-cursor.so.0 /usr/lib/libxcb-cursor.so.0; do
        if [ -e "$c" ]; then cursor="$c"; break; fi
    done
    for c in /usr/share/licenses/xcb-util-cursor/COPYING /usr/share/licenses/xcb-util-cursor/LICENSE \
             /usr/share/doc/xcb-util-cursor/COPYING /usr/share/doc/libxcb-cursor0/copyright; do
        if [ -f "$c" ]; then lic="$c"; break; fi
    done
    [ -n "$cursor" ] && [ -n "$lic" ] \
        || die "libxcb-cursor or its licence is not on this machine. Rocky/Fedora: sudo dnf install xcb-util-cursor"
    cp -L "$cursor" "$SP/PySide6/Qt/lib/libxcb-cursor.so.0"
    cp "$lic" "$D/doc/licenses/libxcb-cursor-MIT.txt"
fi

say "Removing what the app never loads"
python3 "$SRC/scripts/bundle_trim.py" --python "$D/python"

mkdir -p "$D/bin"
cat > "$D/bin/phosphor-calculator" <<'SH'
#!/bin/sh
# Phosphor Calculator with its own Python, isolated from what this computer has.
HERE="$(dirname "$(dirname "$(readlink -f "$0")")")"
unset PYTHONHOME PYTHONPATH PYTHONSTARTUP
exec "$HERE/python/bin/python3" -I -m phosphor_calculator "$@"
SH
chmod 755 "$D/bin/phosphor-calculator"
# unchecked-hash: the folder is read-only once installed, so Python must never want to rewrite these.
"$PYBIN" -I -m compileall -q -f -j 0 --invalidation-mode unchecked-hash -s "$D" -p /phosphor-calculator \
    "$D/python/lib/python$PY" >/dev/null

say "Does it work?"
"$D/bin/phosphor-calculator" --selftest
say "Bundle ready: $D ($(du -sh "$D" | cut -f1))"

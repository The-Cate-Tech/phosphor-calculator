#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# Lay the program out for a package that keeps it in a folder of its own:
#   scripts/install-tree.sh DESTDIR LIBDIR        (for example  pkg /usr/share/phosphor-calculator)
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[ $# -eq 2 ] || { echo "usage: scripts/install-tree.sh DESTDIR LIBDIR" >&2; exit 2; }
P="$(dirname "$(dirname "$2")")"                  # /usr/share/x -> /usr, /app/lib/x -> /app
mkdir -p "$1$2" "$1$P/bin"
( cd "$SRC/src" && tar cf - --exclude=__pycache__ phosphor_calculator phosphor_math ) | tar xf - -C "$1$2" --no-same-owner
sed "s,@LIBDIR@,$2," "$SRC/packaging/launcher.py" > "$1$P/bin/phosphor-calculator"
chmod 755 "$1$P/bin/phosphor-calculator"
"$SRC/scripts/install-data.sh" "$1$P/share"

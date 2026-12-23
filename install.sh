#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
#
# Installs Phosphor Calculator for the current user: its own virtual environment, a launcher
# in ~/.local/bin, a menu entry and icons. Never uses sudo and never touches system Python.
#
#   ./install.sh              install or upgrade
#   ./install.sh --uninstall  remove everything it installed (your history and settings stay)

set -euo pipefail
: "${HOME:?HOME is not set}"

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
VENV="$DATA/phosphor-calculator/venv"
BIN="$HOME/.local/bin"
APPS="$DATA/applications"
HICOLOR="$DATA/icons/hicolor"
ID="io.github.the_cate_tech.PhosphorCalculator"
PATH="$PATH:/usr/sbin:/sbin"                    # ldconfig is not on a Debian user's PATH

say() { printf '\033[1m%s\033[0m\n' "$*"; }
warn() { printf '\033[33m%s\033[0m\n' "$*" >&2; }
die() { printf '\033[31m%s\033[0m\n' "$*" >&2; exit 1; }
refresh() {
    if command -v update-desktop-database >/dev/null; then update-desktop-database "$APPS" 2>/dev/null || true; fi
    if command -v gtk-update-icon-cache >/dev/null; then gtk-update-icon-cache -q -t "$HICOLOR" 2>/dev/null || true; fi
}

case "${1:-}" in
    "") ;;
    --uninstall)
        if [[ -d "$VENV" ]]; then rm -r "${VENV:?}"; fi
        rm -f "${BIN:?}/phosphor-calculator" "${APPS:?}/${ID:?}.desktop" "${DATA:?}/metainfo/${ID:?}.metainfo.xml"
        rm -f "${HICOLOR:?}"/*/apps/"${ID:?}".png "${HICOLOR:?}"/scalable/apps/"${ID:?}".svg
        refresh
        say "Removed. Your history and settings (~/.local/share and ~/.config/phosphor-calculator) were left alone."
        exit 0 ;;
    *) die "Unknown option $1. Use ./install.sh or ./install.sh --uninstall" ;;
esac
[[ "$(id -u)" != 0 || -n "${ALLOW_ROOT:-}" ]] || die "Run this as yourself, without sudo: it installs for one user."

# ---- Python
PY=""
for c in python3 python3.14 python3.13 python3.12 python3.11 python3.10; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
        PY="$c"
        break
    fi
done
[[ -n "$PY" ]] || die "Python 3.10 or newer is required (found none). On Rocky/RHEL/Fedora: sudo dnf install python3"
"$PY" -c 'import venv, ensurepip' 2>/dev/null || die "Python's venv module is missing. Debian/Ubuntu: sudo apt install python3-venv"
say "Using $("$PY" --version) at $(command -v "$PY")"

# ---- system libraries Qt wants (checked, never installed for you)
libs="$(ldconfig -p 2>/dev/null || true)"
missing=()
for lib in libxcb-cursor.so.0 libxkbcommon-x11.so.0 libEGL.so.1 libGL.so.1 libfontconfig.so.1 libdbus-1.so.3; do
    [[ -z "$libs" || "$libs" == *"$lib"* ]] || missing+=("$lib")
done
if ((${#missing[@]})); then
    warn "These system libraries were not found: ${missing[*]}"
    if command -v dnf >/dev/null; then
        warn "  sudo dnf install xcb-util-cursor libxkbcommon-x11 mesa-libEGL libglvnd-glx fontconfig dbus-libs"
    elif command -v apt >/dev/null; then
        warn "  sudo apt install libxcb-cursor0 libxkbcommon-x11-0 libegl1 libgl1 libfontconfig1 libdbus-1-3"
    elif command -v pacman >/dev/null; then
        warn "  sudo pacman -S xcb-util-cursor libxkbcommon-x11 libglvnd fontconfig dbus"
    fi
    die "Install them with the line above, then run ./install.sh again."
fi

# ---- environment and package
say "Creating $VENV"
"$PY" -m venv --clear "$VENV"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
say "Installing Phosphor Calculator and what it needs (about 100 MB from PyPI)"
"$VENV/bin/python" -m pip install --quiet --upgrade "$HERE"
say "Checking that it works"
"$VENV/bin/phosphor-calculator" --selftest || die "The self-test failed; the lines marked FAIL say what is wrong."

# ---- launcher, menu entry, icons
mkdir -p "$BIN"
cat >"$BIN/phosphor-calculator" <<LAUNCH
#!/usr/bin/env bash
exec "$VENV/bin/phosphor-calculator" "\$@"
LAUNCH
chmod +x "$BIN/phosphor-calculator"
bash "$HERE/scripts/install-data.sh" "$DATA"
# The menu may not have ~/.local/bin on its PATH, so this copy names the program in full.
sed -i "s|^Exec=.*|Exec=\"$BIN/phosphor-calculator\"|" "$APPS/$ID.desktop"
refresh

case ":$PATH:" in
    *":$BIN:"*) ;;
    *) warn "$BIN is not on your PATH. Add it, or start the calculator from the menu." ;;
esac
say "Done. Start it from your menu, or run:  phosphor-calculator"

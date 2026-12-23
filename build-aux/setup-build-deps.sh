#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# What building the packages needs, on the machine that builds them. Asks for your password once.
set -euo pipefail
if command -v dnf >/dev/null; then
    want=(python3 python3-pip git curl tar binutils rpm-build desktop-file-utils libappstream-glib xcb-util-cursor
          libxkbcommon libxkbcommon-x11 mesa-libEGL libglvnd-glx fontconfig dbus-libs)
    missing=(); for p in "${want[@]}"; do rpm -q --whatprovides "$p" >/dev/null 2>&1 || missing+=("$p"); done
    [ ${#missing[@]} -eq 0 ] || sudo dnf install -y "${missing[@]}"
    if ! command -v dpkg-deb >/dev/null; then echo "Needed only for the .deb: sudo dnf install dpkg   (on Rocky it is in EPEL)"; fi
elif command -v apt-get >/dev/null; then
    sudo apt-get install -y python3 python3-venv python3-pip git curl binutils dpkg-dev desktop-file-utils appstream \
        libxcb-cursor0 libxkbcommon-x11-0 libegl1 libgl1 fontconfig libdbus-1-3
elif command -v pacman >/dev/null; then
    sudo pacman -S --needed --noconfirm base-devel python python-pip git curl desktop-file-utils appstream \
        xcb-util-cursor libxkbcommon-x11 libglvnd fontconfig
fi

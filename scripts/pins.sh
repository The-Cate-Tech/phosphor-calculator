# shellcheck shell=bash disable=SC2034
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# Versions and SHA-256 hashes of what the self-contained packages carry (DECISIONS D31). The Python
# packages are pinned in packaging/bundle-requirements.txt.
PY="3.12"
PY_FULL="3.12.16"
PBS_RELEASE="20261211"
PBS_SHA_INSTALL="cd959f38722c05b785b263c2514ef9fae32ee0f216de415986e673d6af73dda7"
PBS_SHA_FULL="92d5f5b5020b6e55685ed5893cd5d8701ee948a4da940cfaac7f9532214dd861"
QT_VERSION="6.12.1"
PBS_URL="https://github.com/astral-sh/python-build-standalone/releases/download/$PBS_RELEASE"
PBS_BASE="cpython-$PY_FULL+$PBS_RELEASE-x86_64-unknown-linux-gnu"
PY_INSTALL="$PBS_BASE-install_only.tar.gz"
PY_FULL_ARCHIVE="$PBS_BASE-pgo+lto-full.tar.zst"
app_version() { sed -n 's/^__version__ = "\(.*\)"/\1/p' "$1/src/phosphor_calculator/__init__.py"; }
say() { printf '\033[1;32m==>\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m%s\033[0m\n' "$*" >&2; exit 1; }

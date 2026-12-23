#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# Download everything the self-contained packages need into vendor/, checked by SHA-256. This is
# the only step that uses the network; scripts/build-bundle.sh then works offline, which is what
# lets the RPM build with no network at all. Files already there and correct are kept.
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$SRC/scripts/pins.sh"
V="$SRC/vendor"; mkdir -p "$V/wheels"
if ! { [ -f "$V/$PY_INSTALL" ] && echo "$PBS_SHA_INSTALL  $V/$PY_INSTALL" | sha256sum -c --quiet - 2>/dev/null; }; then
    say "CPython $PY_FULL (python-build-standalone $PBS_RELEASE)"
    curl -fsSL --retry 3 -o "$V/part" "$PBS_URL/${PY_INSTALL//+/%2B}"
    echo "$PBS_SHA_INSTALL  $V/part" | sha256sum -c --quiet - || die "checksum mismatch: CPython"
    mv "$V/part" "$V/$PY_INSTALL"
fi
say "Python packages (pinned, hash-checked)"
python3 -m pip download --quiet --disable-pip-version-check --no-deps --only-binary=:all: --require-hashes \
    --python-version "$PY" --implementation cp --abi cp312 --abi abi3 --abi none \
    --platform manylinux_2_34_x86_64 --platform manylinux_2_28_x86_64 --platform manylinux2014_x86_64 --platform any \
    -r "$SRC/packaging/bundle-requirements.txt" -d "$V/wheels"
say "vendor/ is ready ($(du -sh "$V" | cut -f1)). Everything after this works offline."

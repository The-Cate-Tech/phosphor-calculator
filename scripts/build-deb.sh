#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# Build dist/phosphor-calculator_VERSION_all.deb: small, using Debian 13's own Python and Qt (D31).
# Needs dpkg-deb, which Fedora has, and Rocky through EPEL, in the package "dpkg". The files
# inside belong to root without you being root.
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$SRC/scripts/pins.sh"
command -v dpkg-deb >/dev/null || die "dpkg-deb is missing. Debian has it; on Rocky it is in EPEL: sudo dnf install dpkg"
V="$(app_version "$SRC")"
W="$(mktemp -d -t phosphor-calculator-deb.XXXXXX)"; trap 'rm -rf "${W:?}"' EXIT
umask 022; chmod 755 "$W"
"$SRC/scripts/install-tree.sh" "$W" /usr/share/phosphor-calculator
DOC="$W/usr/share/doc/phosphor-calculator"; mkdir -p "$DOC" "$W/DEBIAN" "$SRC/dist"
install -m644 "$SRC/packaging/deb/copyright" "$SRC/README.md" "$SRC/THIRD-PARTY.md" "$SRC/TRADEMARKS.md" \
    "$SRC/docs/PRIVACY.md" "$DOC/"
install -m644 "$SRC/CHANGELOG.md" "$DOC/NEWS.md"
WHEN="$(sed -n "s/^## $V (\([0-9-]*\).*/\1/p" "$SRC/CHANGELOG.md")"
printf 'phosphor-calculator (%s) stable; urgency=medium\n\n  * What changed is in NEWS.md in this folder.\n\n -- Dennis Godowsky <328848235+The-Cate-Tech@users.noreply.github.com>  %s\n' \
    "$V" "$(LC_ALL=C date -uR -d "$WHEN")" | gzip -9n > "$DOC/changelog.gz"
sed -e "s/@VERSION@/$V/" -e "s/@SIZE@/$(du -sk "$W/usr" | cut -f1)/" "$SRC/packaging/deb/control" > "$W/DEBIAN/control"
install -m755 "$SRC/packaging/deb/postinst" "$SRC/packaging/deb/prerm" "$W/DEBIAN/"
( cd "$W" && find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums )
dpkg-deb --root-owner-group -Zxz --build "$W" "$SRC/dist/phosphor-calculator_${V}_all.deb"

# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# phosphor-release uses deps, test, tarballs and appimage. The rest is for doing it by hand.
.PHONY: deps test tarballs dist appimage rpm deb arch flatpak packages
VERSION := $(shell sed -n 's/^__version__ = "\(.*\)"/\1/p' src/phosphor_calculator/__init__.py)
ID := io.github.the_cate_tech.PhosphorCalculator

deps:
	bash build-aux/setup-build-deps.sh

.venv/ready: pyproject.toml
	python3 -m venv .venv
	.venv/bin/pip install -q -e ".[dev]"
	touch $@

test: .venv/ready
	QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q

# The .deb and the PKGBUILD are made here too, because phosphor-release takes them from dist/.
tarballs dist: arch
	if command -v dpkg-deb >/dev/null; then scripts/build-deb.sh; else echo "No dpkg-deb here: the .deb is skipped"; fi

arch:
	bash build-aux/make-dist.sh
	sum=$$(sha256sum dist/phosphor-calculator-$(VERSION).tar.gz | cut -d' ' -f1); \
	  sed "s/^sha256sums=.*/sha256sums=('$$sum')/" packaging/arch/PKGBUILD > dist/PKGBUILD

appimage:
	bash scripts/build-appimage.sh

rpm:
	[ -f dist/phosphor-calculator-$(VERSION)-vendored.tar ] || bash build-aux/make-dist.sh
	rpmbuild -ba --define "_topdir $(CURDIR)/build/rpm" --define "_sourcedir $(CURDIR)/dist" packaging/rpm/phosphor-calculator.spec
	cp build/rpm/RPMS/x86_64/*.rpm build/rpm/SRPMS/*.rpm dist/

deb:
	scripts/build-deb.sh

flatpak:
	flatpak run org.flatpak.Builder --user --install-deps-from=flathub --force-clean \
	  --repo=build/flatpak-repo build/flatpak build-aux/flatpak/$(ID).yml
	mkdir -p dist
	flatpak build-bundle build/flatpak-repo dist/phosphor-calculator-$(VERSION).flatpak $(ID)

packages: tarballs rpm appimage flatpak

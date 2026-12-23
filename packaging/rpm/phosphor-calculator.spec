# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
#
# RPM for RHEL 10 / Rocky 10 / AlmaLinux 10 and Fedora. The reference build is Rocky 10:
#   make rpm
# Builds with no network: everything it needs is in the vendored tarball. One package carries its
# own Python and Qt (docs/DECISIONS.md D31), because PySide6 and SymPy are not in BaseOS or
# AppStream on EL 10, and nothing outside those may be required.

# Prebuilt official binaries inside: nothing to strip, split into debuginfo or rewrite.
%global debug_package %{nil}
%global _build_id_links none
%global __os_install_post %{nil}
# The bundled libraries are private: never offer them to other packages. What is really needed
# from the system is listed by hand (scripts/check-libs.sh BUNDLE works it out).
%global __provides_exclude_from ^%{_libdir}/%{name}/.*$
%global __requires_exclude_from ^%{_libdir}/%{name}/.*$
%global appid io.github.the_cate_tech.PhosphorCalculator

Name:           phosphor-calculator
Version:        0.2.0
Release:        1%{?dist}
Summary:        Calculator with exact sums, scientific keys and worked steps
# The calculator is GPL-3.0-or-later. The rest are the bundled parts; every text is in the package.
License:        GPL-3.0-or-later AND LGPL-3.0-only AND Python-2.0.1 AND BSD-3-Clause AND BSD-2-Clause AND MIT AND Unicode-3.0 AND OFL-1.1 AND Zlib AND FTL AND IJG AND Apache-2.0
URL:            https://github.com/The-Cate-Tech/phosphor-calculator
Source0:        %{url}/releases/download/v%{version}/%{name}-%{version}-vendored.tar

ExclusiveArch:  x86_64

BuildRequires:  binutils
BuildRequires:  python3
BuildRequires:  desktop-file-utils
BuildRequires:  libappstream-glib
# System libraries, by soname so the same list holds on EL 10 and Fedora. GTK 3 is used only by the
# plug-in that matches GNOME's theme settings, and is loaded only if it is there.
Requires:       libEGL.so.1()(64bit)
Requires:       libGL.so.1()(64bit)
Requires:       libX11-xcb.so.1()(64bit)
Requires:       libX11.so.6()(64bit)
Requires:       libdbus-1.so.3()(64bit)
Requires:       libfontconfig.so.1()(64bit)
Requires:       libfreetype.so.6()(64bit)
Requires:       libgcc_s.so.1()(64bit)
Requires:       libglib-2.0.so.0()(64bit)
Requires:       libgthread-2.0.so.0()(64bit)
Requires:       libstdc++.so.6()(64bit)
Requires:       libwayland-client.so.0()(64bit)
Requires:       libwayland-cursor.so.0()(64bit)
Requires:       libwayland-egl.so.1()(64bit)
Requires:       libxcb-cursor.so.0()(64bit)
Requires:       libxcb-glx.so.0()(64bit)
Requires:       libxcb-icccm.so.4()(64bit)
Requires:       libxcb-image.so.0()(64bit)
Requires:       libxcb-keysyms.so.1()(64bit)
Requires:       libxcb-randr.so.0()(64bit)
Requires:       libxcb-render-util.so.0()(64bit)
Requires:       libxcb-render.so.0()(64bit)
Requires:       libxcb-shape.so.0()(64bit)
Requires:       libxcb-shm.so.0()(64bit)
Requires:       libxcb-sync.so.1()(64bit)
Requires:       libxcb-util.so.1()(64bit)
Requires:       libxcb-xfixes.so.0()(64bit)
Requires:       libxcb-xkb.so.1()(64bit)
Requires:       libxcb.so.1()(64bit)
Requires:       libxkbcommon-x11.so.0()(64bit)
Requires:       libxkbcommon.so.0()(64bit)
Requires:       libz.so.1()(64bit)
Requires:       libzstd.so.1()(64bit)
# The self-test runs during the build, so the build needs them too.
BuildRequires:  libEGL.so.1()(64bit)
BuildRequires:  libGL.so.1()(64bit)
BuildRequires:  libX11-xcb.so.1()(64bit)
BuildRequires:  libX11.so.6()(64bit)
BuildRequires:  libdbus-1.so.3()(64bit)
BuildRequires:  libfontconfig.so.1()(64bit)
BuildRequires:  libfreetype.so.6()(64bit)
BuildRequires:  libgcc_s.so.1()(64bit)
BuildRequires:  libglib-2.0.so.0()(64bit)
BuildRequires:  libgthread-2.0.so.0()(64bit)
BuildRequires:  libstdc++.so.6()(64bit)
BuildRequires:  libwayland-client.so.0()(64bit)
BuildRequires:  libwayland-cursor.so.0()(64bit)
BuildRequires:  libwayland-egl.so.1()(64bit)
BuildRequires:  libxcb-cursor.so.0()(64bit)
BuildRequires:  libxcb-glx.so.0()(64bit)
BuildRequires:  libxcb-icccm.so.4()(64bit)
BuildRequires:  libxcb-image.so.0()(64bit)
BuildRequires:  libxcb-keysyms.so.1()(64bit)
BuildRequires:  libxcb-randr.so.0()(64bit)
BuildRequires:  libxcb-render-util.so.0()(64bit)
BuildRequires:  libxcb-render.so.0()(64bit)
BuildRequires:  libxcb-shape.so.0()(64bit)
BuildRequires:  libxcb-shm.so.0()(64bit)
BuildRequires:  libxcb-sync.so.1()(64bit)
BuildRequires:  libxcb-util.so.1()(64bit)
BuildRequires:  libxcb-xfixes.so.0()(64bit)
BuildRequires:  libxcb-xkb.so.1()(64bit)
BuildRequires:  libxcb.so.1()(64bit)
BuildRequires:  libxkbcommon-x11.so.0()(64bit)
BuildRequires:  libxkbcommon.so.0()(64bit)
BuildRequires:  libz.so.1()(64bit)
BuildRequires:  libzstd.so.1()(64bit)
Requires:       hicolor-icon-theme

Provides:       bundled(python3) = 3.12.16
Provides:       bundled(qt6-qtbase) = 6.12.1
Provides:       bundled(python3dist(sympy)) = 1.14.0
Provides:       bundled(python3dist(mpmath)) = 1.3.0

%description
Phosphor Calculator opens simple and stays simple. Sums are exact: 0.1 + 0.2 is 0.3, and 1/3
times 3 is 1. Each one goes on a history tape. One arrow opens the scientific keys, and "Solve
with steps" writes out the working for equations, derivatives and integrals, with every line
checked before it is shown.

It works fully offline and has no telemetry.

%prep
%autosetup

%build
scripts/build-bundle.sh "$PWD/bundle"

%install
mkdir -p %{buildroot}%{_libdir} %{buildroot}%{_bindir}
cp -a bundle %{buildroot}%{_libdir}/%{name}
ln -s ../%{_lib}/%{name}/bin/%{name} %{buildroot}%{_bindir}/%{name}
scripts/install-data.sh %{buildroot}%{_datadir}

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/%{appid}.desktop
appstream-util validate-relax --nonet %{buildroot}%{_metainfodir}/%{appid}.metainfo.xml
%{buildroot}%{_libdir}/%{name}/bin/%{name} --selftest

%files
%license LICENSE THIRD-PARTY.md TRADEMARKS.md
%doc README.md CHANGELOG.md docs/PRIVACY.md docs/LICENSING.md
%{_bindir}/%{name}
%{_libdir}/%{name}/
%{_datadir}/applications/%{appid}.desktop
%{_metainfodir}/%{appid}.metainfo.xml
%{_datadir}/icons/hicolor/*/apps/%{appid}.*

%changelog
* Wed Dec 23 2026 Dennis Godowsky - 0.2.0-1
- First package: scientific keys, worked steps, PDF and document export

#!/usr/bin/python3 -I
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# Installed as "phosphor-calculator" by the .deb, the Arch package and the Flatpak, which keep the
# program in a folder of its own. -I ignores PYTHONPATH and anything pip put in your home folder,
# so neither can break it.
import sys

sys.path.insert(0, "@LIBDIR@")
from phosphor_calculator.__main__ import main

sys.exit(main())

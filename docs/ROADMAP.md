# Roadmap

Order of work, from the project brief. Each step stops for review.

1. **Questions and disagreements** — done (2026-12-18).
2. **Basic mode with the icon** — done in 0.1.0.
3. **Scientific panel behind the arrow** — powers, roots, trig, logs, constants, deg/rad;
   one arrow on the edge of the basic view; remembered state. 50-digit working, exact
   where an exact answer exists.
4. **Maths engine with worked steps (typed problems, no model)** — SymPy (BSD-3-Clause),
   lazy-loaded so basic mode never pays for it. Hand-style steps for: arithmetic with
   order of operations, fractions, percent, linear equations in one unknown, 2×2 linear
   systems, quadratics (factor, formula, complete the square), rule-by-rule derivatives,
   rule-based integrals. Answer plus check only for everything else.
5. **Model plug-in** — explanation of steps first, then reading images and documents.
   Recognised equation shown typeset; the user confirms or corrects before solving.
   Equations and expressions only in v1.
6. **Packages** — AppImage, tarball, Flatpak (`io.github.the_cate_tech.PhosphorCalculator`),
   Flathub-shaped but not submitted.

## Later

- Word problems (the model sets up the equation; needs a stronger confirm step).
- Export worked solutions to PDF and to .odt with real, editable formula objects, for
  Phosphor Doc Doc.
- Paste into, and take ranges from, the future Phosphor spreadsheet.
- Variables and a small graph view.

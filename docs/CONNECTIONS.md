# How P-Calc connects to the other Phosphor apps

What each connection does, why it exists, and whether it is real today. P-Calc works fully with
none of them.

| app | what happens | why | today |
|---|---|---|---|
| **Phosphor** (local models) | A model asks P-Calc to work something out and quotes the answer. Two tools: `calculate` and `worked_solution`. | Models guess at arithmetic. The suite's rule is that facts come from code and words come from the model. | P-Calc's side works and is tested. Phosphor does not call it yet. |
| **Phosphor Doc-Docs** | "Open in Doc-Docs" saves a worked solution as a document and opens it there. Each line is a formula object. | Homework, a quote or a report ends up in a document, not in a calculator. | Works when the command `phosphor-doc-doc` is installed; the button is hidden when it isn't. Not tried with the real Doc-Docs yet. Not in the Flatpak, which can't start other programs. |
| **Phosphor Doc-Docs and the future spreadsheet** | They can import `phosphor_math` instead of writing their own arithmetic. | One engine, so 0.1 + 0.2 is 0.3 everywhere and a bug is fixed once. | The engine is separate and Qt-free, ready for it. Nothing imports it yet. |
| **Phosphor Notes, Read, Show and any other app** | Copy and paste. Ctrl+C gives a plain number; "Copy" in the steps window gives plain text. | It works with everything and needs no permission. | Works. |

## The link, for whoever writes the other side

Off until someone switches on Menu > "Let Phosphor use P-Calc". While it is on and the window is
open, P-Calc listens on a socket file:

- RPM, AppImage, .deb, Arch and install.sh: `$XDG_RUNTIME_DIR/phosphor-calculator.sock`
- Flatpak: `$XDG_RUNTIME_DIR/app/io.github.the_cate_tech.PhosphorCalculator/phosphor-calculator.sock`

One JSON object per line in, one per line out. `phosphor-calculator --tool-schema` prints the tools
as OpenAI-style function definitions. To try it by hand:

```bash
phosphor-calculator --cmd '{"cmd": "calculate", "expression": "(19.99 + 4.50) * 2 + 8.25%"}'
```

```json
{"ok": true, "data": {"result": "53.02085", "exact": true}}
```

| request | reply `data` |
|---|---|
| `{"cmd": "calculate", "expression": "...", "degrees": true}` | `result` as text, `exact` true or false, `fraction` when it helps |
| `{"cmd": "worked_solution", "problem": "...", "task": "auto", "method": ""}` (task: auto, derivative, integral; method, for quadratics: roots, factor, formula, square) | `text` with the steps, `has_steps`, `kind` |
| `{"cmd": "list_tools"}`, `{"cmd": "version"}`, `{"cmd": "ping"}` | the tools, the version, `"pong"` |

A failure is `{"ok": false, "error": "a sentence a person can read"}`. Limits: 8 KB per request,
four connections at once, 12 seconds per worked solution.

**What it can never do:** read the history, the memory or the display, type into the calculator,
open files, or reach a network. Pass numbers on as given: the model must not round or "correct" them.

## Not built

- Reading an equation from a photo, a scan or a file (docs/ROADMAP.md, step 5).
- Phosphor Link on the phone.

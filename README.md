# pep8.org (prototype)

A modern, readable rendering of [PEP 8](https://peps.python.org/pep-0008/),
built from the official source in [python/peps](https://github.com/python/peps).

The PEP text is never edited by hand. `upstream/pep-0008.rst` is a vendored
copy that a daily GitHub Action refreshes; everything this site adds lives
beside it:

| Path | What it is |
| --- | --- |
| `upstream/` | Official RST + `SYNC.json` (upstream SHA and dates) |
| `notes/` | "In practice" notes, one RST file per section anchor |
| `data/lint_codes.json` | pycodestyle / pep8-naming / Ruff codes per section |
| `templates/index.html` | Page layout, CSS and JS |
| `static/` | Copied to the output as-is (`_headers`, `_redirects` for Cloudflare Pages) |
| `build.py` | docutils render + enhancements, writes `dist/` |

## Build

    python -m venv .venv && .venv/bin/pip install -r requirements.txt
    .venv/bin/python build.py
    open dist/index.html

## Deploy

Cloudflare Pages' Git integration builds every push to `main` (project
`pep8-org`):

- Build command: `pip install -r requirements.txt && python build.py && python tests/check_fidelity.py`
- Build output directory: `dist`
- Environment variable: `PYTHON_VERSION=3.13`

The daily `.github/workflows/sync.yml` job pulls the latest PEP 8
from python/peps and commits it when it changed, which triggers a new
Cloudflare build. It also runs the build and fidelity check as a guard.

## License

PEP 8 itself is in the public domain. Build code: MIT. Notes: CC BY-SA 4.0.

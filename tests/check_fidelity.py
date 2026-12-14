"""Check that every line of every upstream code example appears in dist/index.html.

Run after build.py:  python tests/check_fidelity.py
Only the "# Correct:" / "# Wrong:" marker lines may be dropped (they become labels).
"""

import html
import re
import sys
from pathlib import Path

from docutils import nodes
from docutils.core import publish_doctree

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

_, body = build.split_header((ROOT / "upstream" / "pep-0008.rst").read_text())
doctree = publish_doctree(body, settings_overrides={"report_level": 5})
blocks = [n.astext() for n in doctree.findall(nodes.literal_block)]
rendered = html.unescape(re.sub(r"<[^>]+>", "", (ROOT / "dist" / "index.html").read_text()))

missing = [
    line
    for block in blocks
    for line in block.splitlines()
    if line.strip()
    and not re.match(r"#\s*(Correct|Wrong)\b", line.strip())
    and line not in rendered
]
if missing:
    print(f"{len(missing)} upstream code lines missing from the page:")
    for line in missing:
        print("   ", line)
    sys.exit(1)
print(f"OK: all lines of {len(blocks)} upstream code blocks are on the page.")

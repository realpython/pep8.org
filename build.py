"""Build a modern, static rendering of PEP 8 from the official RST source.

The PEP text in upstream/pep-0008.rst is never edited by hand. Everything
this site adds (layout, Wrong/Correct pairs, linter codes, notes) is layered
on at build time, so syncing with python/peps is just replacing that file.

Usage:  python build.py            -> writes dist/
"""

from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import subprocess
from pathlib import Path

from bs4 import BeautifulSoup
from docutils import nodes, utils
from docutils.core import publish_parts
from docutils.parsers.rst import roles
from jinja2 import Environment, FileSystemLoader
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.filter import Filter
from pygments.lexers import PythonLexer
from pygments.style import Style
from pygments.token import (
    Comment, Keyword, Name, Number, Operator, Punctuation, String, Text, Token,
)

ROOT = Path(__file__).parent
UPSTREAM = ROOT / "upstream" / "pep-0008.rst"
SYNC_INFO = ROOT / "upstream" / "SYNC.json"
NOTES_DIR = ROOT / "notes"
LINT_CODES = ROOT / "data" / "lint_codes.json"
DIST = ROOT / "dist"

# Old pep8.org anchors that upstream later renamed. Fragments survive
# redirects, so keeping these aliases means old deep links still land.
ANCHOR_ALIASES = {
    "if-statements": "multiline-if-statements",
    "break-before-or-after-binary-operator": (
        "should-a-line-break-before-or-after-a-binary-operator"
    ),
}


class CallsFilter(Filter):
    """Mark names that are called (``foo(``) or accessed (``.foo``).

    Pygments' Python lexer only highlights names at their definition, so
    most of PEP 8's examples (which are full of calls) look like plain text.
    """

    def filter(self, lexer, stream):
        tokens = list(stream)
        for i, (ttype, value) in enumerate(tokens):
            if ttype is Name:
                nxt = next((v for t, v in tokens[i + 1:] if t not in Text.Whitespace and t is not Text), "")
                prev = next((v for t, v in reversed(tokens[:i]) if t not in Text.Whitespace and t is not Text), "")
                if nxt.startswith("("):
                    ttype = Name.Function
                elif prev == ".":
                    ttype = Name.Attribute
            yield ttype, value


def _palette(default, muted, keyword, function, constant, string, comment):
    """One cool-toned palette for both themes.

    Deliberately no reds, oranges or greens: those already mean
    "avoid this" / "do this" on the example cards.
    """
    return {
        Token: default,
        Comment: f"italic {comment}",
        Keyword: keyword,
        Keyword.Constant: constant,
        Operator: muted,
        Operator.Word: keyword,
        Punctuation: muted,
        Name.Builtin: constant,
        Name.Builtin.Pseudo: constant,
        Name.Function: function,
        Name.Class: function,
        Name.Decorator: function,
        Name.Attribute: function,
        Name.Exception: constant,
        Name.Namespace: constant,
        Number: constant,
        String: string,
        String.Doc: f"italic {string}",
        String.Affix: keyword,
    }


class LightStyle(Style):
    background_color = "#f6f8fa"
    styles = _palette(
        default="#1f2328", muted="#6e7781", keyword="#6f42c1", function="#0550ae",
        constant="#0e7490", string="#3e4fa8", comment="#6e7781",
    )


class DarkStyle(Style):
    background_color = "#161b22"
    styles = _palette(
        default="#e6edf3", muted="#8b949e", keyword="#c4a7ff", function="#79c0ff",
        constant="#56d4dd", string="#a5b4fc", comment="#8b949e",
    )


def make_lexer() -> PythonLexer:
    lexer = PythonLexer()
    lexer.add_filter(CallsFilter())
    return lexer


# "Note:" or "Note 1:" at the start of a paragraph.
NOTE_RE = re.compile(r"(Note(?: \d+)?):\s*")

# Widest code line (in characters) that still fits in half of a pair.
PAIR_MAX_COLS = 52


def split_header(text: str) -> tuple[dict[str, str], str]:
    """Split the RFC 822-style PEP header from the RST body."""
    header, _, body = text.partition("\n\n\n")
    meta: dict[str, str] = {}
    key = None
    for line in header.splitlines():
        if line[:1].isspace() and key:
            meta[key] += " " + line.strip()
        else:
            key, _, value = line.partition(":")
            meta[key] = value.strip()
    return meta, body


def pep_role(name, rawtext, text, lineno, inliner, options=None, content=None):
    """The python/peps :pep: role: `257`, `257#anchor` or `Title <257#anchor>`."""
    match = re.fullmatch(r"(?s)(.*?)\s*<(\d+)(#[\w-]+)?>", text)
    if match:
        label, num, frag = match.group(1), int(match.group(2)), match.group(3) or ""
    else:
        num_s, _, frag = text.partition("#")
        num, frag = int(num_s), f"#{frag}" if frag else ""
        label = f"PEP {num}"
    url = f"https://peps.python.org/pep-{num:04d}/{frag}"
    return [nodes.reference(rawtext, utils.unescape(label), refuri=url)], []


roles.register_local_role("pep", pep_role)


def render_rst(body: str) -> str:
    parts = publish_parts(
        source=body,
        writer_name="html5",
        settings_overrides={
            "syntax_highlight": "none",
            "pep_base_url": "https://peps.python.org/",
            "pep_file_url_template": "pep-%04d/",
            "initial_header_level": 2,
            "doctitle_xform": False,
            "footnote_references": "superscript",
            "report_level": 3,
            # Curly quotes, en/em dashes and ellipses in prose. Code and
            # inline literals are left untouched by docutils.
            "smart_quotes": True,
        },
    )
    return parts["body"]


def label_of(pre) -> str | None:
    # Upstream marks examples with `:class: good` / `:class: bad`; the
    # "# Correct:" / "# Wrong:" comment is the fallback.
    classes = pre.get("class") or []
    if "good" in classes:
        return "correct"
    if "bad" in classes:
        return "wrong"
    first = pre.get_text().lstrip().splitlines()[0] if pre.get_text().strip() else ""
    if first.startswith("# Correct"):
        return "correct"
    if first.startswith("# Wrong"):
        return "wrong"
    return None


def enhance(html: str, lint_codes: dict, notes: dict) -> tuple[str, list]:
    soup = BeautifulSoup(html, "html.parser")
    formatter = HtmlFormatter(nowrap=True)
    highlighted: list[str] = []

    # 1. Syntax-highlight every code block and tag Correct/Wrong examples.
    for pre in soup.find_all("pre"):
        code = pre.get_text()
        kind = label_of(pre)
        if kind:
            # Drop a leading "# Correct:" / "# Wrong:" line; the visual label
            # replaces it. Blocks marked only by class keep every line.
            first, _, rest = code.lstrip("\n").partition("\n")
            if re.match(r"#\s*(Correct|Wrong)\b", first.strip()):
                code = rest
            pre["data-kind"] = kind
        pre.clear()
        # Insert highlighted HTML after serializing: re-parsing it here
        # would drop whitespace-only text nodes, i.e. the indentation.
        pre.string = f"@@CODE{len(highlighted)}@@"
        highlighted.append(highlight(code.rstrip("\n"), make_lexer(), formatter).rstrip("\n"))
        pre["class"] = ["code"]
        cols = max((len(line) for line in code.splitlines()), default=0)
        wrapper = soup.new_tag("figure", attrs={"class": f"example {kind or 'neutral'}", "data-cols": str(cols)})
        if kind:
            cap = soup.new_tag("figcaption")
            cap.string = "Do this" if kind == "correct" else "Avoid this"
            wrapper.append(cap)
        btn = soup.new_tag("button", attrs={"class": "copy", "type": "button", "aria-label": "Copy code"})
        btn.string = "Copy"
        pre.wrap(wrapper)
        wrapper.append(btn)

    # 2. Put adjacent Wrong/Correct examples side by side.
    for fig in soup.select("figure.example.wrong, figure.example.correct"):
        if fig.parent and "pair" in (fig.parent.get("class") or []):
            continue
        group = [fig]
        sib = fig.find_next_sibling()
        while sib is not None and sib.name == "figure" and (
            "wrong" in sib["class"] or "correct" in sib["class"]
        ):
            group.append(sib)
            sib = sib.find_next_sibling()
        kinds = {("wrong" if "wrong" in g["class"] else "correct") for g in group}
        if len(group) >= 2 and kinds == {"wrong", "correct"}:
            # Side by side only when the code fits in half the width;
            # otherwise stack the examples (still "avoid" before "do").
            widest = max(int(g["data-cols"]) for g in group)
            layout = "side" if widest <= PAIR_MAX_COLS else "stack"
            pair = soup.new_tag("div", attrs={"class": f"pair {layout}"})
            fig.insert_before(pair)
            # Show "avoid" first, then "do", left to right.
            for g in sorted(group, key=lambda g: "correct" in g["class"]):
                pair.append(g.extract())

    # 3. "Note:" / "Note 1:" paragraphs become small callouts.
    for para in soup.find_all("p"):
        first = para.contents[0] if para.contents else None
        if not isinstance(first, str):
            continue
        match = NOTE_RE.match(first)
        if not match:
            continue
        rest = first[match.end():]
        # "Note: there is ..." -> "There is ..."; text that starts with code
        # or a symbol (e.g. ``__names``) lives in its own node and is left alone.
        if rest[:1].islower():
            rest = rest[0].upper() + rest[1:]
        first.replace_with(rest)
        body = soup.new_tag("span", attrs={"class": "callout-body"})
        for child in list(para.contents):
            body.append(child.extract())
        label = soup.new_tag("span", attrs={"class": "callout-label"})
        label.string = match.group(1)
        para.append(label)
        para.append(body)
        para["class"] = ["callout"]

    # 4. Headings: permalinks, linter badges, notes; collect the TOC.
    toc = []
    for section in soup.find_all("section"):
        sid = section.get("id")
        heading = section.find(re.compile(r"^h[2-4]$"), recursive=False)
        if not sid or heading is None:
            continue
        level = int(heading.name[1])
        title = heading.get_text().strip()
        toc.append({"id": sid, "title": title, "level": level})

        # The "#" is drawn by CSS, so it doesn't become part of the heading
        # text that search engines and screen readers see.
        link = soup.new_tag("a", href=f"#{sid}", attrs={"class": "anchor", "aria-label": f"Link to {title}"})
        heading.append(link)

        codes = lint_codes.get(sid)
        if codes:
            # A disclosure, not hover tooltips, so the rule descriptions
            # are reachable by keyboard and touch too.
            row = soup.new_tag("details", attrs={"class": "lint"})
            summary = soup.new_tag("summary")
            lab = soup.new_tag("span", attrs={"class": "lint-label"})
            lab.string = "Linter rules"
            summary.append(lab)
            for c in codes:
                tag = soup.new_tag("code", attrs={"class": "lint-code"})
                tag.string = c["code"]
                summary.append(tag)
            row.append(summary)
            rules = soup.new_tag("dl", attrs={"class": "lint-list"})
            for c in codes:
                dt_ = soup.new_tag("dt")
                code = soup.new_tag("code")
                code.string = c["code"]
                dt_.append(code)
                dd = soup.new_tag("dd")
                dd.string = c["desc"]
                rules.append(dt_)
                rules.append(dd)
            row.append(rules)
            heading.insert_after(row)

        note = notes.get(sid)
        if note:
            aside = soup.new_tag("aside", attrs={"class": "note"})
            h = soup.new_tag("div", attrs={"class": "note-title"})
            h.string = note["title"]
            src = soup.new_tag("span", attrs={"class": "note-source"})
            src.string = "Added by Real Python, not part of PEP 8"
            h.append(src)
            aside.append(h)
            aside.append(BeautifulSoup(note["html"], "html.parser"))
            # Place the note at the end of the section's own text, before subsections.
            first_sub = section.find("section", recursive=False)
            if first_sub:
                first_sub.insert_before(aside)
            else:
                section.append(aside)

    # 5. Invisible alias anchors for old pep8.org deep links.
    for old, new in ANCHOR_ALIASES.items():
        target = soup.find(id=new)
        if target is not None:
            span = soup.new_tag("span", id=old, attrs={"class": "alias"})
            target.insert(0, span)

    html = str(soup)
    for i, code_html in enumerate(highlighted):
        html = html.replace(f"@@CODE{i}@@", code_html, 1)
    return html, toc


def load_notes() -> dict:
    notes = {}
    for path in sorted(NOTES_DIR.glob("*.rst")):
        text = path.read_text()
        meta, _, body = text.partition("\n---\n")
        fields = dict(line.split(":", 1) for line in meta.strip().splitlines())
        fields = {k.strip(): v.strip() for k, v in fields.items()}
        notes[fields["section"]] = {
            "title": fields["title"],
            "html": publish_parts(body, writer_name="html5", settings_overrides={"report_level": 3})["body"],
        }
    return notes


SITE_URL = "https://pep8.org/"


# What the page's text is built from. A commit touching any of these is a
# content change; layout and build changes are not.
CONTENT_PATHS = ["upstream/pep-0008.rst", "notes", "data"]


def published_date(meta: dict) -> str:
    """PEP header "05-Jul-2001" -> "2001-07-05"."""
    return dt.datetime.strptime(meta["Created"], "%d-%b-%Y").date().isoformat()


def modified_date(sync: dict) -> str:
    """Last change to the page's content: upstream PEP 8 or our notes and lint codes.

    Falls back to the upstream date when git history isn't available
    (e.g. a shallow clone that doesn't reach the last content commit).
    """
    dates = [sync["upstream_modified"]] if sync.get("upstream_modified") else []
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%cs", "--", *CONTENT_PATHS],
            cwd=ROOT, capture_output=True, text=True, timeout=10,
        ).stdout.strip()
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", out):
            dates.append(out)
    except (OSError, subprocess.SubprocessError):
        pass
    return max(dates) if dates else dt.date.today().isoformat()


def structured_data(meta: dict, published: str, modified: str) -> dict:
    """schema.org TechArticle describing the page, for search engines."""
    authors = [re.sub(r"\s*<[^>]*>", "", a).strip() for a in meta["Author"].split(",")]
    return {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": "PEP 8: Style Guide for Python Code",
        "description": (
            "PEP 8, the official Python style guide, with side-by-side examples "
            "and the linter rules for each section."
        ),
        "url": SITE_URL,
        "mainEntityOfPage": SITE_URL,
        "image": SITE_URL + "og.png",
        "inLanguage": "en",
        "datePublished": published,
        "dateModified": modified,
        "author": [{"@type": "Person", "name": a} for a in authors],
        "publisher": {
            "@type": "Organization",
            "name": "Real Python",
            "url": "https://realpython.com/",
        },
        "isBasedOn": "https://peps.python.org/pep-0008/",
        "about": {"@type": "ComputerLanguage", "name": "Python"},
    }


def join_names(names: list[str]) -> str:
    """["A", "B", "C"] -> "A, B and C"."""
    return names[0] if len(names) < 2 else ", ".join(names[:-1]) + " and " + names[-1]


def main() -> None:
    meta, body = split_header(UPSTREAM.read_text())
    sync = json.loads(SYNC_INFO.read_text()) if SYNC_INFO.exists() else {}
    lint_codes = json.loads(LINT_CODES.read_text()) if LINT_CODES.exists() else {}
    content, toc = enhance(render_rst(body), lint_codes, load_notes())

    published, modified = published_date(meta), modified_date(sync)
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True)
    page = env.get_template("index.html").render(
        meta=meta,
        authors=join_names([re.sub(r'\s*<[^>]*>', '', a).strip() for a in meta['Author'].split(',')]),
        content=content,
        toc=toc,
        sync=sync,
        built=dt.date.today().isoformat(),
        published=published,
        modified=modified,
        ld_json=json.dumps(structured_data(meta, published, modified)).replace("</", "<\\/"),
        pygments_light=HtmlFormatter(style=LightStyle).get_style_defs(".light .code"),
        pygments_dark=HtmlFormatter(style=DarkStyle).get_style_defs(".dark .code"),
    )

    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "static", DIST)
    (DIST / "index.html").write_text(page)
    lastmod = modified
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <url><loc>{SITE_URL}</loc><lastmod>{lastmod}</lastmod></url>\n"
        "</urlset>\n"
    )
    print(f"Built dist/index.html: {len(toc)} sections, {page.count('class=\"pair ')} example pairs")


if __name__ == "__main__":
    main()

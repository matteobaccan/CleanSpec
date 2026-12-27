#!/usr/bin/env python3
"""Build the Clean Spec website (landing page + online edition) into build/site/.

Usage:
    python tools/build_site.py                # writes build/site/
    python tools/build_site.py --out some/dir

Requires Pandoc on PATH. The site is static: one landing page, one HTML page per
manuscript file under read/, and the assets in site/. Downloads point at the
latest GitHub Release, which the Build Book workflow publishes on every push.
"""
from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parent.parent
MANUSCRIPT = ROOT / "manuscript"
SITE_SRC = ROOT / "site"

REPO_URL = "https://github.com/matteobaccan/CleanSpec"
SITE_URL = "https://matteobaccan.github.io/CleanSpec/"
DOWNLOAD_URL = REPO_URL + "/releases/latest/download/clean-spec."
KATEX = "https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/"
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs"

# Same part boundaries as build/build.ps1: prefix of the first file in each part.
PARTS = [
    ("00", "Front Matter"),
    ("01", "Part I: Why Specifications Matter Now"),
    ("05", "Part II: Anatomy of a Clean Spec"),
    ("10", "Part III: Verification, Validation, and Agentic Workflows"),
    ("13", "Part IV: Spec Smells and Refactorings"),
    ("15", "Part V: Case Studies and Practice"),
    ("18", "Back Matter"),
]
NAV_TITLES = {"00": "Preface and How to Read This Book"}

AUTHOR_NOTE = re.compile(r"^<!--\s*AUTHOR:.*?-->\s*\n", re.S | re.M)
MERMAID_FENCE = re.compile(r"^```mermaid\n(.*?)\n```$", re.S | re.M)
H1 = re.compile(r"^# (.+)$", re.M)
H2 = re.compile(r'<h2 id="([^"]+)">(.*?)</h2>', re.S)
TAG = re.compile(r"<[^>]+>")


@dataclass
class Page:
    prefix: str
    stem: str
    title: str
    part: str
    body: str = ""
    sections: list[tuple[str, str]] = field(default_factory=list)

    @property
    def href(self) -> str:
        return f"{self.stem}.html"

    @property
    def nav_title(self) -> str:
        return NAV_TITLES.get(self.prefix, self.title)


def part_of(prefix: str) -> str:
    current = PARTS[0][1]
    for start, name in PARTS:
        if prefix >= start:
            current = name
    return current


def pandoc(markdown: str) -> str:
    result = subprocess.run(
        ["pandoc", "--from", "markdown+smart", "--to", "html5",
         "--math-method=katex", "--wrap=none"],
        input=markdown.encode("utf-8"), capture_output=True, check=False,
    )
    if result.returncode != 0:
        sys.exit("pandoc failed:\n" + result.stderr.decode("utf-8", "replace"))
    return result.stdout.decode("utf-8")


def load_pages() -> list[Page]:
    pages = []
    for path in sorted(MANUSCRIPT.glob("[0-9][0-9]-*.md")):
        text = path.read_text(encoding="utf-8")
        text = AUTHOR_NOTE.sub("", text)
        title = H1.search(text).group(1).strip()
        # Mermaid goes through as raw HTML so the browser can render it.
        text = MERMAID_FENCE.sub(
            lambda m: f'<pre class="mermaid">\n{html.escape(m.group(1))}\n</pre>', text)
        page = Page(path.name[:2], path.stem, title, part_of(path.name[:2]))
        page.body = pandoc(text)
        page.sections = [(i, TAG.sub("", t)) for i, t in H2.findall(page.body)]
        pages.append(page)
    return pages


def render(name: str, **values: str) -> str:
    template = Template((SITE_SRC / name).read_text(encoding="utf-8"))
    return template.substitute(
        repo=REPO_URL, site=SITE_URL, download=DOWNLOAD_URL, **values)


def sidebar(pages: list[Page], current: Page) -> str:
    out, part = [], None
    for page in pages:
        if page.part != part:
            if part is not None:
                out.append("</ol>")
            part = page.part
            out.append(f'<p class="nav-part">{html.escape(part)}</p><ol>')
        here = page is current
        attr = ' aria-current="page"' if here else ""
        out.append(f'<li><a href="{page.href}"{attr}>{html.escape(page.nav_title)}</a>')
        if here and page.sections:
            out.append('<ul class="nav-sections">')
            out += [f'<li><a href="#{i}">{t}</a></li>' for i, t in page.sections]
            out.append("</ul>")
        out.append("</li>")
    out.append("</ol>")
    return "\n".join(out)


def pager(pages: list[Page], index: int) -> str:
    def link(page: Page, rel: str, label: str) -> str:
        return (f'<a class="pager-{rel}" rel="{rel}" href="{page.href}">'
                f"<span>{label}</span>{html.escape(page.nav_title)}</a>")
    prev = link(pages[index - 1], "prev", "Previous") if index else "<span></span>"
    nxt = link(pages[index + 1], "next", "Next") if index + 1 < len(pages) else "<span></span>"
    return prev + nxt


def head_extras(body: str) -> str:
    extras = []
    if 'class="math' in body:
        extras.append(f'<link rel="stylesheet" href="{KATEX}katex.min.css">')
        extras.append(f'<script defer src="{KATEX}katex.min.js"></script>')
    if 'class="mermaid"' in body:
        extras.append(f'<script type="module" data-mermaid="{MERMAID}" src="../assets/mermaid.js"></script>')
    return "\n".join(extras)


def contents(pages: list[Page]) -> str:
    out, part = [], None
    for page in pages:
        if page.part != part:
            if part is not None:
                out.append("</ol></section>")
            part = page.part
            out.append(f'<section class="toc-part"><h3>{html.escape(part)}</h3><ol>')
        out.append(f'<li><a href="read/{page.href}">{html.escape(page.nav_title)}</a></li>')
    out.append("</ol></section>")
    return "\n".join(out)


def build(out: Path) -> None:
    if shutil.which("pandoc") is None:
        sys.exit("pandoc not found on PATH")
    pages = load_pages()
    if out.exists():
        shutil.rmtree(out)
    (out / "read").mkdir(parents=True)
    shutil.copytree(SITE_SRC / "assets", out / "assets")
    shutil.copy(ROOT / "assets/cover/cover.png", out / "assets/cover.png")
    shutil.copy(ROOT / "assets/social/social-preview.png", out / "social-preview.png")
    (out / ".nojekyll").write_text("", encoding="utf-8")

    for index, page in enumerate(pages):
        page_html = render(
            "page.html",
            title=html.escape(page.title),
            part=html.escape(page.part),
            href=page.href,
            head=head_extras(page.body),
            sidebar=sidebar(pages, page),
            body=page.body,
            pager=pager(pages, index),
        )
        (out / "read" / page.href).write_text(page_html, encoding="utf-8")

    words = sum(len(TAG.sub(" ", p.body).split()) for p in pages)
    (out / "index.html").write_text(
        render("index.html", contents=contents(pages), first=pages[0].href,
               words=f"{round(words, -3):,}"),
        encoding="utf-8")
    (out / "404.html").write_text(render("404.html"), encoding="utf-8")
    print(f"Wrote {out} ({len(pages)} pages, ~{words:,} words)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "site")
    build(parser.parse_args().out.resolve())

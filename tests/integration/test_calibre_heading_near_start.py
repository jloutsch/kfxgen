"""A book heading among a section's first blocks prints with no TOC label
over it, through calibre (#492).

Since #481 only a heading that was the section's first block took the
label's place. A heading after an epigraph, or written in a table cell,
still had kfxgen's label printed above the section. Kindle Previewer 4.0.3
prints the book as written. A section with no heading near its start keeps
its label.

It needs calibre installed, so it is `slow` (run with `pytest -m slow`) and
skips when `ebook-convert` is not found. CI has no calibre, so this is
local-only.
"""

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "plugin"))
sys.path.insert(0, str(REPO))

from tests._kfx_introspect import by_type, iter_entries, load_fragments, val  # noqa: E402
from tests.integration.test_calibre_contents_links import _build  # noqa: E402
from tests.integration.test_calibre_table_rows import (  # noqa: E402
    _ebook_convert,
    calibre,  # noqa: F401  (fixture)
)

pytestmark = [pytest.mark.slow, pytest.mark.integration]

FILES = {
    "c1.xhtml": "<p>An epigraph line.</p><h1>Chapter 1</h1><p>S1 text.</p>",
    "c2.xhtml": "<table><tr><td><h1>Chapter 2</h1></td></tr></table><p>S2 text.</p>",
    "c3.xhtml": "<p>S3 text.</p><p>More.</p>",
}
TOC = [
    ("Chapter One", "c1.xhtml"),
    ("Chapter Two", "c2.xhtml"),
    ("Chapter Three", "c3.xhtml"),
]


def test_a_heading_near_the_start_takes_the_labels_place(calibre):  # noqa: F811
    tmp, _env, version = calibre
    epub, kfx = tmp / "head492.epub", tmp / "head492.kfx"
    _build(epub, FILES, TOC, "head492")
    _ebook_convert(calibre, epub, kfx, True)
    frags = load_fragments(kfx)
    content = {str(f.fid): list(val(f)["$146"]) for f in by_type(frags, "$145")}
    lines = [
        str(content[str(e["$145"]["name"])][int(e["$145"]["$403"])])
        for st in by_type(frags, "$259")
        for e in iter_entries(val(st)["$146"])
        if hasattr(e, "get") and e.get("$145")
    ]
    assert lines == [
        "An epigraph line.",
        "Chapter 1",
        "S1 text.",
        "Chapter 2",
        "S2 text.",
        # No heading: the label stays, so the section has a visible start.
        "Chapter Three",
        "S3 text.",
        "More.",
    ], f"calibre {version}"


BX = "border:1px solid black;padding:0.5em"
BOXED_FILES = {
    "d1.xhtml": "<p>E1 lead words.</p><table><tr><td>"
    f"<div style='{BX}'><h3>Epsilon</h3><p>E2 text.</p></div></td><td>E3 plain</td>"
    "</tr></table><p>E4 after.</p>",
    "d2.xhtml": f"<table><tr><td><div style='{BX}'><h3>G1 cell head</h3>"
    "<p>G2 text.</p></div></td><td>G3 plain</td></tr></table><p>G4 after.</p>",
    "d3.xhtml": "<p>N1 text.</p><p>More.</p>",
}
BOXED_TOC = [("Epsilon", "d1.xhtml"), ("Gamma", "d2.xhtml"), ("Nu", "d3.xhtml")]


def test_a_heading_in_a_box_in_a_table_cell_takes_the_labels_place(calibre):  # noqa: F811
    """A bordered box in a cell is a box since #645, its heading inside it.
    Kindle Previewer 4.0.3 prints no label over the section, as for a
    heading in a plain cell (QA's probe on #650, 2026-11-01). kfxgen printed
    its label: "Epsilon" twice where the cell's heading is the label (#660)."""
    tmp, _env, version = calibre
    epub, kfx = tmp / "head660.epub", tmp / "head660.kfx"
    _build(epub, BOXED_FILES, BOXED_TOC, "head660")
    _ebook_convert(calibre, epub, kfx, True)
    frags = load_fragments(kfx)
    content = {str(f.fid): list(val(f)["$146"]) for f in by_type(frags, "$145")}
    lines = [
        str(content[str(e["$145"]["name"])][int(e["$145"]["$403"])])
        for st in by_type(frags, "$259")
        for e in iter_entries(val(st)["$146"])
        if hasattr(e, "get") and e.get("$145")
    ]
    assert lines == [
        "E1 lead words.",
        "Epsilon",
        "E2 text.",
        "E3 plain",
        "E4 after.",
        "G1 cell head",
        "G2 text.",
        "G3 plain",
        "G4 after.",
        "Nu",
        "N1 text.",
        "More.",
    ], f"calibre {version}: {lines}"


TITLE = "font-size:2em;font-weight:bold;text-transform:uppercase"
STYLED_FILES = {
    "r1.xhtml": f'<p style="{TITLE}">R1 Kobo Aura</p>'
    "<p>R1 water baby strap.</p><p>R1 text.</p>",
    "r2.xhtml": "<p>R2 plain line.</p><p>R2 text.</p>",
    # A box first: the styled paragraph after it isn't the opening.
    "r3.xhtml": f"<div style='{BX}'><p style=\"{TITLE}\">R3 boxed.</p></div>"
    "<p>R3 text.</p>",
    # The rest of the section in a box: its paragraphs are the main text.
    "r4.xhtml": f'<p style="{TITLE}">R4 Title</p>'
    f"<div style='{BX}'><p>R4 boxed text.</p></div>",
    # A table's text has no style: the paragraph after it is the main text,
    # against which the title is larger.
    "r5.xhtml": '<p style="font-size:2em">R5 Title</p><table><tr><td>'
    + "R5 a long cell of words. " * 8
    + "</td></tr></table><p>R5 text.</p>",
    # kfxgen prints a copyright page at one size of its own: a first
    # paragraph larger in its CSS isn't larger there (QA on #864).
    "r6.xhtml": '<p style="font-size:1.1em">R6 All rights reserved.</p>'
    "<p>R6 text.</p><p>R6 more.</p>",
}
STYLED_TOC = [
    ("Review: Kobo", "r1.xhtml"),
    ("Review: Plain", "r2.xhtml"),
    ("Review: Boxed", "r3.xhtml"),
    ("Review: Box after", "r4.xhtml"),
    ("Review: Table after", "r5.xhtml"),
    ("Copyright", "r6.xhtml"),
]


def test_a_first_paragraph_set_as_a_title_takes_the_labels_place(calibre):  # noqa: F811
    """Linux Voice sets each article's title as a 2em bold paragraph, not a
    heading. Kindle Previewer 4.0.6 prints it with no label over it; kfxgen
    printed "Review: Kobo Aura H2O" above "Kobo Aura H2O" (#856). A first
    paragraph set as the rest of the section is keeps the label."""
    tmp, _env, version = calibre
    epub, kfx = tmp / "head856.epub", tmp / "head856.kfx"
    _build(epub, STYLED_FILES, STYLED_TOC, "head856")
    _ebook_convert(calibre, epub, kfx, True)
    frags = load_fragments(kfx)
    content = {str(f.fid): list(val(f)["$146"]) for f in by_type(frags, "$145")}
    lines = [
        str(content[str(e["$145"]["name"])][int(e["$145"]["$403"])])
        for st in by_type(frags, "$259")
        for e in iter_entries(val(st)["$146"])
        if hasattr(e, "get") and e.get("$145")
    ]
    assert lines == [
        "R1 Kobo Aura",
        "R1 water baby strap.",
        "R1 text.",
        "Review: Plain",
        "R2 plain line.",
        "R2 text.",
        "Review: Boxed",
        "R3 boxed.",
        "R3 text.",
        "R4 Title",
        "R4 boxed text.",
        "R5 Title",
        ("R5 a long cell of words. " * 8).strip(),
        "R5 text.",
        "Copyright",
        "R6 All rights reserved.",
        "R6 text.",
        "R6 more.",
    ], f"calibre {version}: {lines}"

"""Table border-collapse and cell spacing through calibre (#850).

On the Paperwhite, Gutenberg's Calculus Made Easy (pg33283) showed its
`border-collapse: collapse` tables with borders broken between rows: kfxgen
wrote every table separate, cells 0.9pt apart. Kindle Previewer 4.0.6 writes
the table's own collapse as `$150` and its cell spacing as `$456` (vertical)
and `$457` (horizontal). Each case below is a table of probe P850, with the
values Previewer 4.0.6 wrote for it. This converts them with the real
`ebook-convert`, so calibre's own CSS handling is in the path.

It needs calibre installed, so it is `slow` (run with `pytest -m slow`) and
skips when `ebook-convert` is not found. CI has no calibre, so this is
local-only.
"""

import sys
import zipfile
from decimal import Decimal
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "plugin"))
sys.path.insert(0, str(REPO))

from tests._kfx_introspect import by_type, load_fragments, val  # noqa: E402
from tests.integration.test_calibre_table_rows import (  # noqa: E402
    _ebook_convert,
    calibre,  # noqa: F401  (fixture)
)

pytestmark = [pytest.mark.slow, pytest.mark.integration]

PT, EM = "$318", "$308"
#: id: (table attributes, table style, wrapper style), Previewer's
#: ($150, $456, $457).
CASES = {
    "T01": (("", "", None), (False, (0.9, PT), (0.9, PT))),
    "T02": (("", "border-collapse:collapse", None), (True, (0.9, PT), (0.9, PT))),
    "T03": (("", "border-collapse:separate", None), (False, (0.9, PT), (0.9, PT))),
    "T04": (('cellspacing="0"', "", None), (False, (0, PT), (0, PT))),
    "T05": (('cellspacing="5"', "", None), (False, (2.25, PT), (2.25, PT))),
    "T06": (('cellspacing="10"', "", None), (False, (4.5, PT), (4.5, PT))),
    "T07": (("", "border-spacing:0", None), (False, (0, PT), (0, PT))),
    "T08": (("", "border-spacing:4px", None), (False, (1.8, PT), (1.8, PT))),
    "T09": (("", "border-spacing:1em", None), (False, (1, EM), (1, EM))),
    "T10": (("", "border-spacing:3pt", None), (False, (3, PT), (3, PT))),
    "T11": (("", "border-spacing:4px 12px", None), (False, (5.4, PT), (1.8, PT))),
    "T12": (
        ('cellspacing="10"', "border-collapse:collapse", None),
        (True, (4.5, PT), (4.5, PT)),
    ),
    "T13": (("", "", "border-collapse:collapse"), (False, (0.9, PT), (0.9, PT))),
    "T14": (("", "border-spacing:0.5em", None), (False, (0.5, EM), (0.5, EM))),
    "T15": (
        ('cellspacing="0"', "border-spacing:6px", None),
        (False, (2.7, PT), (2.7, PT)),
    ),
    "T16": (
        ("", "border-collapse:collapse;border-spacing:6px", None),
        (True, (2.7, PT), (2.7, PT)),
    ),
    "T17": (("", "border-spacing:1rem", None), (False, (0.9, PT), (0.9, PT))),
    "T18": (('cellspacing="2"', "", None), (False, (0.9, PT), (0.9, PT))),
    "T19": (("", "", "border-spacing:6px"), (False, (0.9, PT), (0.9, PT))),
    "T20": (("", "border-spacing:0.3em", None), (False, (0.3, EM), (0.3, EM))),
    # QA on #852, each checked in Previewer 4.0.6: the book's own 2px beats
    # a cellspacing, by a class rule (Q01, Q11) or a style attribute (Q13).
    "Q01": (('class="c2" cellspacing="0"', "", None), (False, (0.9, PT), (0.9, PT))),
    "Q11": (
        ('class="c2" cellspacing="0"', "border-collapse:collapse", None),
        (True, (0.9, PT), (0.9, PT)),
    ),
    "Q13": (
        ('cellspacing="7"', "border-spacing:2px", None),
        (False, (0.9, PT), (0.9, PT)),
    ),
    # A capitalised property in the style attribute (QA's S12 on #852).
    "S12": (
        ('cellspacing="5"', "BORDER-SPACING:2px", None),
        (False, (0.9, PT), (0.9, PT)),
    ),
    # calibre passes these on as written (QA on #852).
    "N01": (("", "border-spacing:4PX", None), (False, (1.8, PT), (1.8, PT))),
    "N02": (('cellspacing=" 5 "', "", None), (False, (2.25, PT), (2.25, PT))),
}


def _page():
    body = []
    for cid, ((attrs, style, wrap), _) in CASES.items():
        st = f' style="{style}"' if style else ""
        table = (
            f"<table {attrs}{st}><tr><td>{cid}</td><td>b</td></tr>"
            "<tr><td>c</td><td>d</td></tr></table>"
        )
        body.append(
            f'<p>{cid}</p><div style="{wrap}">{table}</div>'
            if wrap
            else f"<p>{cid}</p>{table}"
        )
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html PUBLIC '
        '"-//W3C//DTD XHTML 1.1//EN" "http://www.w3.org/TR/xhtml11/DTD/xhtml11.dtd">\n'
        '<html xmlns="http://www.w3.org/1999/xhtml"><head><title>T</title>'
        '<link rel="stylesheet" type="text/css" href="s.css"/></head>'
        f"<body><h1>Table borders</h1>{''.join(body)}</body></html>"
    )


def _build(path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr(
            "META-INF/container.xml",
            '<?xml version="1.0"?><container version="1.0" '
            'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
            '<rootfile full-path="content.opf" '
            'media-type="application/oebps-package+xml"/></rootfiles></container>',
        )
        z.writestr(
            "content.opf",
            '<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" '
            'version="2.0" unique-identifier="i"><metadata '
            'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="i">t'
            "</dc:identifier><dc:title>Table spacing</dc:title><dc:language>en"
            '</dc:language></metadata><manifest><item id="c" href="c.xhtml" '
            'media-type="application/xhtml+xml"/><item id="s" href="s.css" '
            'media-type="text/css"/></manifest><spine><itemref idref="c"/>'
            "</spine></package>",
        )
        z.writestr("c.xhtml", _page())
        z.writestr(
            "s.css",
            "td { border: 2px solid black; padding: 0.25em }\n.c2 { border-spacing: 2px }\n",
        )


def _tables(kfx):
    """{first cell text: the $278 entry} for every table."""
    frags = load_fragments(kfx)
    text = {str(val(f)["name"]): list(val(f)["$146"]) for f in by_type(frags, "$145")}
    out = {}

    def first(e):
        if isinstance(e, dict):
            ref = e.get("$145")
            if ref is not None:
                return str(text[str(ref["name"])][int(ref["$403"])])
            for k in e.get("$146", []):
                s = first(k)
                if s:
                    return s
        return ""

    def walk(e):
        if isinstance(e, dict):
            if str(e.get("$159")) == "$278":
                out[first(e)] = e
            for k in e.get("$146", []):
                walk(k)

    for story in by_type(frags, "$259"):
        walk(val(story))
    return out


@pytest.fixture(scope="module")
def tables(calibre):  # noqa: F811
    tmp, _env, _version = calibre
    epub, kfx = tmp / "spacing.epub", tmp / "spacing.kfx"
    _build(epub)
    _ebook_convert(calibre, epub, kfx, native=True)
    return _tables(kfx)


def _length(v):
    return (float(Decimal(str(v["$307"]))), str(v["$306"]))


@pytest.mark.parametrize("cid", sorted(CASES))
def test_a_table_keeps_its_collapse_and_spacing_through_calibre(tables, cid):
    collapse, vertical, horizontal = CASES[cid][1]
    table = tables[cid]
    assert table["$150"] is collapse
    assert _length(table["$456"]) == (pytest.approx(vertical[0]), vertical[1])
    assert _length(table["$457"]) == (pytest.approx(horizontal[0]), horizontal[1])

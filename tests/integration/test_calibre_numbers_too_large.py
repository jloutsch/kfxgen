"""A book with a CSS number too large to use converts, through calibre's
real Stylizer (#867).

Each of these failed kfxgen's whole build: an infinite decimal reached the
Ion writer (TypeError), or a huge finite one failed rounding
(InvalidOperation). With Kindle Previewer installed the plugin fell back to
it; without, no book was written. The unit cases are in
tests/unit/test_numbers_too_large.py.

It needs calibre installed, so it is `slow` (run with `pytest -m slow`) and
skips when `ebook-convert` is not found. CI has no calibre, so this is
local-only.
"""

import subprocess
import sys
import zipfile
from decimal import Decimal
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "plugin"))
sys.path.insert(0, str(REPO))

from tests._kfx_introspect import by_type, load_fragments, val  # noqa: E402
from tests.integration.test_calibre_floats import _build  # noqa: E402
from tests.integration.test_calibre_table_rows import (  # noqa: E402
    EBOOK_CONVERT,
    calibre,  # noqa: F401  (fixture)
)
from tests.integration.test_kfxlib_diff import upstream_kfxlib  # noqa: E402, F401

pytestmark = [pytest.mark.slow, pytest.mark.integration]

HUGE = "9" * 400  # infinite as a float
BIG = "1" + "0" * 308  # finite, overflows when multiplied
TINY = "0." + "0" * 29 + "1"  # 1e-30: the cell padding is divided by it (#872)
CASES = {
    "font-size": f'<p style="font-size:{HUGE}%">N1 words.</p>',
    "line-height": f'<p style="line-height:{HUGE}em">N1 words.</p>',
    "line-height-inf": '<p style="line-height:inf">N1 words.</p>',
    "border": f'<p style="border:{HUGE}em solid black">N1 words.</p>',
    # Deckle's three (on #867): each overflows only when multiplied.
    "span-padding": (
        '<p>N1 a <span style="border:1px solid black;font-size:2em;'
        f'padding-left:{BIG}em">word</span> here.</p>'
    ),
    "box-padding": f'<div style="border:1px solid;font-size:2em;padding-top:{BIG}em">N1 box.</div>',
    "cell-padding": (
        f'<table><tr><td style="padding-bottom:{BIG}%">N1 a</td><td>b</td></tr></table>'
    ),
    # Failed rounding, not the writer.
    "box-padding-left": f'<div style="border:1px solid;font-size:2em;padding-left:{BIG}em">N1 box.</div>',
    "border-spacing": f'<table style="border-spacing:{HUGE}em"><tr><td>N1 a</td><td>b</td></tr></table>',
    # Deckle's (#872): too small, not too large.
    "tiny-table-width": (
        f'<table width="{TINY}%"><tr><td style="padding-left:1em">N1 a</td><td>b</td></tr></table>'
    ),
    "tiny-table-css-width": (
        f'<table style="width:{TINY}%"><tr><td style="padding-right:1em">N1 a</td><td>b</td></tr></table>'
    ),
}


@pytest.mark.parametrize("name", list(CASES))
def test_the_book_converts(calibre, name):  # noqa: F811
    tmp, env, version = calibre
    epub, kfx = tmp / f"big867-{name}.epub", tmp / f"big867-{name}.kfx"
    _build(epub, [("N1", CASES[name]), ("N2", "<p>N2 after.</p>")], "")
    run = subprocess.run(
        [EBOOK_CONVERT, str(epub), str(kfx)], env=env, capture_output=True, text=True
    )
    out = run.stdout + run.stderr
    assert "Native KFX generation failed" not in out, (
        f"calibre {version}: {out[-1500:]}"
    )
    assert run.returncode == 0 and kfx.exists(), f"calibre {version}: {out[-1500:]}"
    text = " ".join(
        str(s) for f in by_type(load_fragments(kfx), "$145") for s in val(f)["$146"]
    )
    assert "N1" in text and "N2 after." in text, f"calibre {version}"


LONG = "9" * 20  # past 8 bytes, the most kfxlib reads for an int (#869)


@pytest.mark.parametrize(
    "html",
    [
        f'<ol start="{LONG}"><li>N1 item</li></ol>',
        f'<ol><li>N1 a</li><li value="{LONG}">N1 b</li></ol>',
    ],
    ids=["start", "value"],
)
def test_a_huge_list_number_reads_back(calibre, upstream_kfxlib, html):  # noqa: F811
    tmp, env, version = calibre
    epub, kfx = tmp / "big869.epub", tmp / "big869.kfx"
    _build(epub, [("N1", html), ("N2", "<p>N2 after.</p>")], "")
    run = subprocess.run(
        [EBOOK_CONVERT, str(epub), str(kfx)], env=env, capture_output=True, text=True
    )
    assert run.returncode == 0 and kfx.exists(), f"calibre {version}"
    upstream_kfxlib(str(kfx)).decode_book()  # raised "length (9) > max (8)"


def _page(style, body):
    return (
        '<?xml version="1.0" encoding="utf-8"?><!DOCTYPE html>'
        '<html xmlns="http://www.w3.org/1999/xhtml"><head><title>p</title>'
        f"<style>{style}</style></head><body>{body}</body></html>"
    )


def _two_page_book(path):
    """QA's book on #870: a 1e6px root on the first page only, so the second
    page's h1 is 32px against a 1e6px main text size. The main size is the
    one with the most text: with one paragraph fewer here it was 16px."""
    prose = "words that run on for a while so the paragraph has some length."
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
            'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>R870</dc:title>'
            '<dc:identifier id="i">r870</dc:identifier><dc:language>en</dc:language>'
            '</metadata><manifest><item id="c1" href="c1.xhtml" '
            'media-type="application/xhtml+xml"/><item id="c2" href="c2.xhtml" '
            'media-type="application/xhtml+xml"/><item id="ncx" href="toc.ncx" '
            'media-type="application/x-dtbncx+xml"/></manifest><spine toc="ncx">'
            '<itemref idref="c1"/><itemref idref="c2"/></spine></package>',
        )
        z.writestr(
            "toc.ncx",
            '<?xml version="1.0"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" '
            'version="2005-1"><head/><docTitle><text>r</text></docTitle><navMap>'
            '<navPoint id="a" playOrder="1"><navLabel><text>One</text></navLabel>'
            '<content src="c1.xhtml"/></navPoint><navPoint id="b" playOrder="2">'
            '<navLabel><text>Two</text></navLabel><content src="c2.xhtml"/>'
            "</navPoint></navMap></ncx>",
        )
        z.writestr(
            "c1.xhtml",
            _page(
                "html { font-size: 1000000px } p.d { font-size: 2rem; margin-left: 3rem }",
                f'<h1>One</h1><p class="d">N1 {prose}</p><p>N1b {prose}</p>'
                f"<p>N1c {prose}</p>",
            ),
        )
        z.writestr("c2.xhtml", _page("", f"<h1>Two</h1><p>N2 after {prose}</p>"))


def test_a_small_heading_in_a_huge_main_size_converts(calibre):  # noqa: F811
    # 32px / 1e6px rounded to a size of 0, and its space was divided by it (#870).
    tmp, env, version = calibre
    epub, kfx = tmp / "r870.epub", tmp / "r870.kfx"
    _two_page_book(epub)
    run = subprocess.run(
        [EBOOK_CONVERT, str(epub), str(kfx)], env=env, capture_output=True, text=True
    )
    out = run.stdout + run.stderr
    assert "Native KFX generation failed" not in out, (
        f"calibre {version}: {out[-1500:]}"
    )
    assert run.returncode == 0 and kfx.exists(), f"calibre {version}: {out[-1500:]}"
    text = " ".join(
        str(s) for f in by_type(load_fragments(kfx), "$145") for s in val(f)["$146"]
    )
    assert "N1 words" in text and "N2 after" in text, f"calibre {version}"
    # The smallest size 4 places write, not the main size.
    sizes = {
        val(f)["$16"]["$307"]
        for f in by_type(load_fragments(kfx), "$157")
        if "$16" in val(f)
    }
    assert Decimal("0.0001") in sizes, f"calibre {version}: {sizes}"

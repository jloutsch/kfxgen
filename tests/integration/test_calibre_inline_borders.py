"""Borders on words inside a paragraph, through calibre (#859): its computed
`border-*`, `padding-*` and `display` reach the run. The rules and probe ids
are in tests/unit/test_inline_borders.py.

It needs calibre installed, so it is `slow` and skips when `ebook-convert`
is not found.
"""

import pytest

from tests._kfx_introspect import load_fragments
from tests.integration.test_calibre_table_rows import (
    _ebook_convert,
    calibre,  # noqa: F401  (fixture)
)
from tests.integration.test_calibre_vertical_writing import _write
from tests.unit.test_drop_caps import _found

pytestmark = [pytest.mark.slow, pytest.mark.integration]

CSS = (
    ".b { border: 1px solid black } .pad { border: 1px solid black; padding: 2px 5px }"
    " .u { border-bottom: 2px dotted #008800 } .cur { border: 1px solid }"
    " .ib { border: 1px solid black; display: inline-block; width: 80% }"
    " .cap { float: left; font-size: 3em; border: 1px solid black }"
    " p.box { border: 1px solid black }"
)
LONG = "It runs on long enough to wrap beside the large letter for three lines."
BODY = (
    "<h1>Chapter</h1><p>V00 A paragraph.</p>"
    '<p>X01 a <code class="b">X01 box</code> z</p>'
    '<p>X02 a <span class="pad">X02 <b>bold</b> box</span> z</p>'
    '<p>X03 a <span class="u">X03 box</span> z</p>'
    '<p>X04 a <span class="cur">X04 box</span> z</p>'
    '<p>X05 a <span class="ib">X05 box</span> z</p>'
    '<p class="box">X06 plain words z</p>'
    f'<p><span class="cap">X</span>07 {LONG}</p>'
    '<ul><li>X08 a <span class="b">X08 box</span> z</li></ul>'
    '<table><tr><td>X09 a <span class="b">X09 box</span> z</td><td>x</td></tr></table>'
    '<h2>X10 a <span class="b">X10 box</span> z</h2>'
    '<p>X11 a <a class="u" href="#x11" id="x11">X11 link</a> z</p>'
    '<p>X12 a <a class="b" href="#x11">X12 box</a> z</p>'
    "<p>V99 A paragraph.</p>"
)


@pytest.fixture(scope="module")
def found(calibre):  # noqa: F811
    tmp, _env, _version = calibre
    epub, kfx = tmp / "p859.epub", tmp / "p859.kfx"
    _write(epub, False, CSS, CSS, lang="en", ch1=BODY)
    _ebook_convert(calibre, epub, kfx, True)
    return _found(load_fragments(kfx))


def _bordered(found, pid, key="$93"):
    ((_own, runs),) = [v for k, v in found.items() if k.startswith(pid)]
    return [(t, st) for t, st in runs if key in st]


@pytest.mark.parametrize("pid", ["X01", "X04", "X05", "X08", "X09", "X10", "X12"])
def test_the_box_is_one_run(found, pid):
    ((text, style),) = _bordered(found, pid)
    assert text == f"{pid} box"
    assert float(style["$93"]["$307"]) == 0.45
    assert str(style["$88"]) == "$328"
    assert "$83" not in style


def test_a_bold_word_inside_and_the_padding(found):
    ((text, style),) = _bordered(found, "X02")
    assert text == "X02 bold box"
    assert float(style["$52"]["$307"]) == pytest.approx(0.075)
    assert float(style["$53"]["$307"]) == pytest.approx(0.1875)


def test_one_side_in_its_colour(found):
    ((text, style),) = _bordered(found, "X03", "$96")
    assert text == "X03 box"
    assert int(style["$86"]) == 0xFF008800
    assert "$93" not in style


@pytest.mark.parametrize("pid", ["X06", "X07"])
def test_a_paragraphs_own_or_a_drop_caps_is_no_runs(found, pid):
    assert _bordered(found, pid) == []


def test_a_links_own_line_under_it_is_not_drawn(found):
    assert _bordered(found, "X11", "$96") == []


@pytest.mark.parametrize("vertical", ["body", ".v"])
def test_in_vertical_text_the_padding_keeps_its_sides(calibre, vertical):  # noqa: F811
    # QA's X08, X27 on #858: kfxgen's slots for a vertical file's paddings
    # (#247) turned a run's a quarter. T11: not in a vertical block of a
    # horizontal page, whose slots aren't turned.
    tmp, _env, _version = calibre
    name = f"p859v{vertical.strip('.')}"
    epub, kfx = tmp / f"{name}.epub", tmp / f"{name}.kfx"
    css = (
        f"{vertical} {{ writing-mode: vertical-rl; -epub-writing-mode: vertical-rl }}"
        " .pad { border: 1px solid black; padding: 0.1em 0.2em 0.3em 0.4em }"
    )
    body = (
        "<h1>Chapter</h1><p>X14 words.</p>"
        '<div class="v"><p>X13 a <span class="pad">X13 box</span> z</p></div>'
    )
    _write(epub, vertical == "body", css, css, ch1=body)
    _ebook_convert(calibre, epub, kfx, True)
    ((text, style),) = _bordered(_found(load_fragments(kfx)), "X13")
    assert text == "X13 box"
    assert {k: float(style[k]["$307"]) for k in ("$52", "$55", "$54", "$53")} == {
        "$52": 0.1,
        "$55": 0.2,
        "$54": 0.3,
        "$53": 0.4,
    }

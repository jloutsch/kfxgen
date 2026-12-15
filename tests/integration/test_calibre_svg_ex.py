"""A MathJax-style SVG picture sized in ex, through calibre (#844).

Gutenberg's Calculus Made Easy (pg33283) sizes each equation picture in ex,
and its SVG states a size in MathJax units, a thousand to the em. Before
#844 the ex size was dropped, so on the Paperwhite every symbol filled the
page, and its PNG was rasterised at up to 1920 px. This checks the size,
baseline shift and pixels kfxgen writes after calibre's CSS flattening.

It needs calibre installed, so it is `slow` (run with `pytest -m slow`) and
skips when `ebook-convert` is not found. CI has no calibre, so this is
local-only.
"""

import math
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "plugin"))
sys.path.insert(0, str(REPO))

from tests._kfx_introspect import by_type, iter_entries, load_fragments, val  # noqa: E402
from tests.integration.test_calibre_table_rows import (  # noqa: E402
    _ebook_convert,
    calibre,  # noqa: F401  (fixture)
)
import tests.integration.test_calibre_svg_img as svg_img  # noqa: E402

pytestmark = [pytest.mark.slow, pytest.mark.integration]

#: A ∂ as MathJax writes it: its size in MathJax units.
MATHJAX = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="566px" height="738px" '
    'viewBox="0 -716 566 738"><rect y="-716" width="566" height="738"/></svg>'
)
PAGE = (
    '<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml">'
    "<head><title>c</title></head><body><h1>Chapter One</h1>"
    '<p>Let <img src="attrs.svg" alt="d" style="vertical-align: -0.5ex; '
    'width: 1.176ex; height: 1.595ex;"/> be small.</p>'
    '<p>Plain <img src="viewbox.svg" alt="v"/> here.</p>'
    '<p>Cell <img src="cell.svg" alt="c"/> too.</p>'
    "</body></html>"
)

#: 1ex = 0.44em; twice Previewer's 26.7 px to the em.
WIDTH_EM = 1.176 * 0.44
PX_PER_EM = 2 * 12 / 0.45


@pytest.fixture(scope="module")
def pictures(calibre, monkeypatch_module):  # noqa: F811
    """Each picture in reading order: (pixels w, h, $56 width, $31 shift)."""
    tmp, _env, version = calibre
    monkeypatch_module.setitem(svg_img.SVGS, "attrs.svg", MATHJAX)
    monkeypatch_module.setattr(svg_img, "XHTML", PAGE)
    epub, kfx = tmp / "svg-ex.epub", tmp / "svg-ex.kfx"
    svg_img._build(epub)
    _ebook_convert(calibre, epub, kfx, True)
    frags = load_fragments(kfx)
    dims = {
        str(f.fid): (int(val(f)["$422"]), int(val(f)["$423"]))
        for f in by_type(frags, "$164")
    }
    styles = {
        str(f.fid): {str(k): v for k, v in val(f).items()}
        for f in by_type(frags, "$157")
    }
    out = []
    for st in by_type(frags, "$259"):
        for e in iter_entries(val(st)["$146"]):
            if str(e.get("$159")) != "$271":
                continue
            style = dict(styles.get(str(e.get("$157")), {}))
            style.update({str(k): v for k, v in e.items()})
            w = style.get("$56")
            shift = style.get("$31")
            out.append(
                (
                    *dims[str(e["$175"])],
                    (float(w["$307"]), str(w["$306"])) if w else None,
                    float(shift["$307"]) if shift else None,
                )
            )
    return out, version


@pytest.fixture(scope="module")
def monkeypatch_module():
    mp = pytest.MonkeyPatch()
    yield mp
    mp.undo()


def test_an_ex_sized_picture_is_drawn_at_that_size_in_em(pictures):
    out, version = pictures
    w = out[0][2]
    assert w is not None and w[1] == "$308", f"calibre {version}: {out}"
    assert w[0] == pytest.approx(WIDTH_EM, abs=1e-3), f"calibre {version}: {out}"


def test_an_ex_sized_picture_keeps_its_baseline_shift(pictures):
    out, version = pictures
    assert out[0][3] is not None and out[0][3] < 0, f"calibre {version}: {out}"


def test_an_ex_sized_svg_is_rasterised_for_its_drawn_size(pictures):
    """Width bound: ceil(0.5174em x 53.3 px) = 28 px, not the 1132 px twice
    its stated 566 would give."""
    out, version = pictures
    assert out[0][0] == math.ceil(WIDTH_EM * PX_PER_EM), f"calibre {version}: {out}"


def test_svgs_the_page_does_not_size_keep_twice_their_own_size(pictures):
    """#440's sizes, unchanged: each at twice its own."""
    out, version = pictures
    assert [p[:2] for p in out[1:]] == [(600, 300), (200, 100)], (
        f"calibre {version}: {out}"
    )

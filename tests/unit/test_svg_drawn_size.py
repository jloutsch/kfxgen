"""An SVG picture sized in ex is drawn at that size, and rasterised for it
(#844).

Gutenberg's Calculus Made Easy (pg33283) draws its 2,273 equations as
MathJax SVG files, each sized on the page in ex: `width: 2.471ex`. kfxgen
took no ex size, so each picture fell back to the size the SVG states,
which MathJax gives in its own units, a thousand to the em: on the
Paperwhite every symbol filled the page, and the PNGs, drawn at twice
that size, came to 133 MB.
"""

from __future__ import annotations

import pytest

from kfxgen.converter import (
    _SVG_PX_PER_EM,
    _drawn_picture_px,
    _img_inline_extras,
    _img_size_hint,
    _make_img_token,
    extract_images_from_oeb,
)
from kfxgen.image_optimize import svg_to_png
from kfxgen.inline_style import ex_as_em
from tests.unit.test_svg_pictures import PNG_SIG, SVG, _Book, _fake_rasterizer, _Parsed

pytestmark = [pytest.mark.unit]


class _Img:
    """An <img> with no attributes: its size comes from the resolver."""

    def get(self, _name, default=None):
        return default


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2.471ex", "1.0872em"),
        ("-0.025ex", "-0.011em"),
        (".5ex", "0.22em"),
        ("10EX", "4.4em"),
        ("1.5em", "1.5em"),
        ("3px", "3px"),
        ("auto", "auto"),
        ("1.2.3ex", "1.2.3ex"),
        ("", ""),
    ],
)
def test_an_ex_length_is_written_in_em_as_previewer_reads_it(value, expected):
    """1ex = 0.44em, the rule `parse_css_length` already uses (#486)."""
    assert ex_as_em(value) == expected


def test_a_picture_sized_in_ex_keeps_its_size():
    css = {"width": "2.471ex", "height": "1.595ex"}
    assert _img_size_hint(_Img(), lambda _e: css) == "w=1.0872em"


def test_a_picture_sized_in_ex_keeps_its_height_and_baseline_shift():
    """A fraction sits below the line: `vertical-align: -1.552ex`."""
    css = {
        "width": "4.1ex",
        "height": "4.588ex",
        "vertical-align": "-1.552ex",
    }
    assert _img_inline_extras(_Img(), lambda _e: css) == "h=2.0187em;va=-0.6829em"


def _chapter(*tokens):
    return [{"title": "c", "blocks": [{"text": " ".join(tokens)}], "text": ""}]


@pytest.mark.parametrize("sizes", [("w=1em", "w=2em"), ("w=2em", "w=1em")])
def test_an_svg_is_bounded_by_the_largest_em_size_its_pictures_draw(sizes):
    """Largest wins in either order, not the last one seen."""
    chapters = _chapter(
        *(_make_img_token("img/m.svg", "d", s) for s in sizes),
        _make_img_token("img/t.svg", "t", "h=0.5em"),
    )
    assert _drawn_picture_px(chapters) == {
        "m.svg": (2 * _SVG_PX_PER_EM, None),
        "t.svg": (None, 0.5 * _SVG_PX_PER_EM),
    }


def test_tokens_in_nested_blocks_count():
    """Tables, boxes and lists hold their blocks deeper in the chapter."""
    token = _make_img_token("m.svg", "d", "w=1em")
    chapters = [
        {"blocks": [{"type": "table", "rows": [[{"blocks": [{"text": token}]}]]}]}
    ]
    assert _drawn_picture_px(chapters) == {"m.svg": (_SVG_PX_PER_EM, None)}


@pytest.mark.parametrize("other", [None, "w=50%", "w=200px", "w=2rem"])
def test_an_svg_also_drawn_unsized_or_in_other_units_keeps_its_own_size(other):
    """Bounded by the em size alone, its other picture would be drawn
    blurred: it is left to #440's twice-its-own-size."""
    chapters = _chapter(
        _make_img_token("m.svg", "d", "w=1em"),
        _make_img_token("m.svg", "d", other),
    )
    assert _drawn_picture_px(chapters) == {}


def test_the_drawn_size_bounds_the_rasterised_box(monkeypatch):
    """A MathJax ∂ states 566x738 "px": its box was 1476 px. Drawn 0.7em
    high, it needs about 37."""
    seen = []

    def rasterize_svg(data=None, **kw):
        seen.append(kw)
        return PNG_SIG + b"x" * 200

    _fake_rasterizer(monkeypatch, rasterize_svg, (566, 738))
    assert svg_to_png(SVG, drawn=(None, 36.6)) == (PNG_SIG + b"x" * 200, (566, 738))
    assert svg_to_png(SVG, drawn=(20.2, None))[1] == (566, 738)
    assert svg_to_png(SVG, drawn=(5000, 5000))[1] == (566, 738)
    assert seen == [
        {"width": 1476, "height": 37},
        {"width": 21, "height": 1476},
        {"width": 1476, "height": 1476},
    ]


def test_extraction_passes_each_svg_its_drawn_bound(monkeypatch):
    seen = []

    def rasterize_svg(data=None, **kw):
        seen.append(kw)
        return PNG_SIG + b"x" * 200

    _fake_rasterizer(monkeypatch, rasterize_svg)
    book = _Book([_Parsed("OEBPS/m.svg", SVG), _Parsed("OEBPS/n.svg", SVG)])
    extract_images_from_oeb(book, _NullLog(), drawn_px={"m.svg": (50, None)})
    assert seen == [{"width": 50, "height": 400}, {"width": 400, "height": 400}]


class _NullLog:
    def info(self, *_a):
        pass

    warn = debug = info

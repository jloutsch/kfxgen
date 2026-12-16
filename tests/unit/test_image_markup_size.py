import os
import sys
import tempfile

import pytest
from lxml import etree

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "plugin"))

from kfxgen import converter as _conv  # noqa: E402
from kfxgen._img_tokens import IMG_TOKEN_RE  # noqa: E402
from kfxgen.converter import extract_blocks_from_html  # noqa: E402
from kfxgen.kfxlib_minimal.ion import IS  # noqa: E402
from kfxgen.native_generator import (  # noqa: E402
    NativeKFXGenerator,
    _height_as_width_pct,
    _parse_size_hint,
)
from tests._helpers import jpeg_of  # noqa: E402
from tests._kfx_introspect import by_type, load_fragments, val  # noqa: E402

pytestmark = pytest.mark.unit


def _doc(body):
    xhtml = f'<html xmlns="http://www.w3.org/1999/xhtml"><body>{body}</body></html>'
    return etree.fromstring(xhtml.encode())


def _tokens(blocks):
    """(href, alt, size) of every image token, in document order."""
    return [m.group(1, 2, 3) for b in blocks for m in IMG_TOKEN_RE.finditer(b["text"])]


# ── converter: what the markup asks for ─────────────────────────────────────


class TestImageSizeHint:
    def test_height_attribute_is_carried(self):
        # A page-scan EPUB's front matter: <img height="98%">.
        blocks = extract_blocks_from_html(
            _doc('<p class="image"><img alt="Image" height="98%" src="p.jpg"/></p>')
        )
        assert _tokens(blocks) == [("p.jpg", "Image", "h=98%")]

    def test_width_wins_over_height(self):
        # Both attributes given: Amazon emits the width alone.
        blocks = extract_blocks_from_html(
            _doc('<div><img src="p.jpg" width="390" height="625"/></div>')
        )
        assert _tokens(blocks) == [("p.jpg", "", "w=390")]

    def test_css_beats_the_attribute_and_max_is_ignored(self):
        def resolver(elem):
            if elem.tag.endswith("img"):
                return {"width": "50%", "height": None, "max-width": "100%"}
            return {}

        blocks = extract_blocks_from_html(
            _doc('<div><img src="p.jpg" height="98%"/></div>'), style_resolver=resolver
        )
        assert _tokens(blocks) == [("p.jpg", "", "w=50%")]

    def test_auto_is_not_a_size(self):
        # calibre's comic pages: .calibre2 { width: auto; height: auto }
        blocks = extract_blocks_from_html(
            _doc('<div><img src="p.jpg"/></div>'),
            style_resolver=lambda elem: {"width": "auto", "height": "auto"},
        )
        assert _tokens(blocks) == [("p.jpg", "", None)]

    def test_natural_size_has_no_hint(self):
        blocks = extract_blocks_from_html(_doc('<p><img src="p.jpg"/></p>'))
        assert _tokens(blocks) == [("p.jpg", "", None)]

    def test_two_field_token_still_matches(self):
        m = IMG_TOKEN_RE.fullmatch("\x00IMG\x01a.jpg\x01alt\x00")
        assert m.groups() == ("a.jpg", "alt", None, None, None)


# ── generator: the $157 the size becomes ────────────────────────────────────


def _build(text, images, cover=None):
    gen = NativeKFXGenerator()
    with tempfile.NamedTemporaryFile(suffix=".kfx", delete=False) as f:
        path = f.name
    try:
        kwargs = {
            "title": "T",
            "author": "A",
            "chapters": [{"title": "Pages", "text": text}],
            "output_path": path,
            "images": images,
        }
        if cover is not None:
            kwargs["cover_image"] = cover
        gen.generate_full_book(**kwargs)
        return load_fragments(path)
    finally:
        os.unlink(path)


def _token(href, size=None):
    return _conv._make_img_token(href, "", size)


def _style(frags, fid):
    styles = {str(f.fid): val(f) for f in by_type(frags, "$157")}
    assert fid in styles, f"{fid} not among {sorted(styles)}"
    return styles[fid]


def _magnitude(style, key):
    return float(str(style[IS(key)][IS("$307")]))


class TestSizedImageStyles:
    IMAGES = {"images/p.jpg": jpeg_of(390, 625)}

    def test_height_percent_becomes_57(self):
        frags = _build(_token("p.jpg", "h=98%"), self.IMAGES)
        s = _style(frags, "s_img_h0")
        assert _magnitude(s, "$57") == 98.0
        assert IS("$56") not in s
        assert IS("$65") in s  # max-width guard stays

    def test_css_width_percent_passes_through(self):
        s = _style(_build(_token("p.jpg", "w=50%"), self.IMAGES), "s_img_w0")
        assert _magnitude(s, "$56") == 50.0

    def test_width_length_is_divided_by_the_column(self):
        # width="200" -> 200 / 512 of the column, the same arithmetic as a
        # natural width (#145, #467).
        s = _style(_build(_token("p.jpg", "w=200"), self.IMAGES), "s_img_w0")
        assert _magnitude(s, "$56") == round(200 / 512 * 100, 3)

    def test_em_width_is_sixteen_pixels_an_em(self):
        s = _style(_build(_token("p.jpg", "w=10em"), self.IMAGES), "s_img_w0")
        assert _magnitude(s, "$56") == round(160 / 512 * 100, 3)

    def test_unsized_image_is_still_sized_by_its_pixels(self):
        s = _style(_build(_token("p.jpg"), self.IMAGES), "s_img_w0")
        assert _magnitude(s, "$56") == round(390 / 512 * 100, 3)

    def test_one_style_per_distinct_size(self):
        sizes = ["h=98%", "h=98%", "w=50%"]
        frags = _build("\n\n".join(_token("p.jpg", s) for s in sizes), self.IMAGES)
        names = sorted(
            str(f.fid) for f in by_type(frags, "$157") if "img" in str(f.fid)
        )
        assert names == ["s_img_h0", "s_img_w0"]

    @pytest.mark.parametrize(
        ("hint", "w", "h", "pct"),
        [
            # Kindle Previewer 4.0.3's $56 for each (P848, #848): the height
            # in points (1em 12pt, 1px 0.45pt) at the picture's shape, over
            # a 384pt page, capped at 100, rounded half up.
            ("h=2.64em", 600, 400, 12.375),
            ("h=6em", 602, 400, 28.219),
            ("h=20em", 604, 400, 94.375),
            ("h=40em", 606, 400, 100.0),
            ("h=100px", 614, 400, 17.988),
            ("h=48pt", 616, 400, 19.25),
            ("h=100", 620, 400, 18.164),
            ("h=2.64em", 422, 600, 5.803),
        ],
    )
    def test_height_length_gives_the_width_of_its_shape(self, hint, w, h, pct):
        images = {"images/p.jpg": jpeg_of(w, h)}
        s = _style(_build(_token("p.jpg", hint), images), "s_img_w0")
        assert _magnitude(s, "$56") == pct
        assert IS("$57") not in s

    def test_floated_height_length_gives_the_width_of_its_shape(self):
        # P848 F01: float:left; height:2.64em on a 628x400 JPEG -> 12.953%.
        token = _conv._make_img_token("p.jpg", "", "h=2.64em", "left")
        frags = _build(token, {"images/p.jpg": jpeg_of(628, 400)})
        assert _magnitude(_style(frags, "s_img_f0"), "$56") == 12.953

    def test_a_plain_picture_in_vertical_text_keeps_its_own_rule(self):
        # Previewer sizes pictures in a vertical book's horizontal blocks by
        # height (#755), not by this rule; #848 leaves them as they were.
        chunk = {"size": "h=2.64em", "plain": True}
        assert _height_as_width_pct(chunk, 600, 400) is None
        assert _height_as_width_pct({"size": "h=2.64em"}, 600, 400) == 12.375

    @pytest.mark.parametrize("hint", ["h=0%", "h=0", "h=0em"])
    def test_a_zero_height_keeps_the_pixel_rule(self, hint):
        # QA on #849: "h=0%" reached the height rule and failed the book
        # (KeyError '%'); main converts it by the picture's pixels.
        s = _style(_build(_token("p.jpg", hint), self.IMAGES), "s_img_w0")
        assert _magnitude(s, "$56") == round(390 / 512 * 100, 3)
        assert _height_as_width_pct({"size": hint}, 390, 625) is None

    def test_hint_parser_edges(self):
        # A height in a length needs the picture's shape, so the parser
        # leaves it to the generator (#848); a width is capped at the column.
        assert _parse_size_hint("h=200px", 496) is None
        assert _parse_size_hint("w=900px", 496) == ("w", 100.0)
        assert _parse_size_hint("w=0", 496) is None
        assert _parse_size_hint(None, 496) is None
        assert _parse_size_hint("w=12pt", 496) == ("w", round(16 / 496 * 100, 3))


# ── the token's own delimiters, in values the book supplies ─────────────────

_NUL, _FIELD, _SPACE = "\x00", "\x01", "\x02"


class TestTokenFieldInjection:
    """href and alt are written between the token's delimiters, and every
    field of an EPUB is attacker-controlled (SECURITY.md). Adding the size
    field made a 0x01 in either value open a field that is not there: the
    book chose the image's width and lost part of its own alt text."""

    def test_field_separator_in_alt_cannot_open_a_size(self):
        token = _conv._make_img_token("p.jpg", f"photo{_FIELD}w=100%")
        href, alt, size = IMG_TOKEN_RE.fullmatch(token).group(1, 2, 3)
        assert (href, alt) == ("p.jpg", "photow=100%")
        assert size is None

    def test_field_separator_in_href_cannot_shift_the_fields(self):
        token = _conv._make_img_token(f"p.jpg{_FIELD}w=100%", "alt")
        href, alt, size = IMG_TOKEN_RE.fullmatch(token).group(1, 2, 3)
        assert (href, alt, size) == ("p.jpgw=100%", "alt", None)

    def test_a_nul_cannot_end_the_token_early(self):
        # The #133 shape: the tail escapes the token and reaches the reader
        # as raw control bytes.
        token = _conv._make_img_token("p.jpg", f"photo{_NUL}tail")
        assert IMG_TOKEN_RE.sub("", token) == ""
        assert IMG_TOKEN_RE.fullmatch(token).group(2) == "phototail"

    def test_the_space_escape_is_still_stripped_from_input(self):
        token = _conv._make_img_token("p.jpg", f"a{_SPACE}b c")
        assert IMG_TOKEN_RE.fullmatch(token).group(2) == f"ab{_SPACE}c"

    def test_ordinary_alt_and_a_real_size_are_untouched(self):
        token = _conv._make_img_token("images/p.jpg", "a photo", "h=98%")
        assert IMG_TOKEN_RE.fullmatch(token).group(1, 2, 3) == (
            "images/p.jpg",
            f"a{_SPACE}photo",
            "h=98%",
        )

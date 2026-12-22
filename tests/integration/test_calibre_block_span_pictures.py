"""A picture in a `display: block` span inside a paragraph, through calibre
(#851).

Kindle Previewer 4.0.6 (probe P851, decoded) splits the paragraph round
such a span: the picture is a block of its own, placed by the span's
text-align (B01-B03); words beside it in the span are a paragraph of its
own, aligned as the span (B06). A floated span stays in the paragraph, as
Previewer keeps Gutenberg pg65580's `float: left; width: 100%` ones. kfxgen
kept every such picture in the paragraph's line, at the left: on the
Paperwhite (5.19.2) Previewer's pg33283 centred its equations and kfxgen's
did not. This checks calibre's computed `display`, `float` and inherited
`text-align` reach the plugin. Unit tests: tests/unit/test_block_span_pictures.py.

It needs calibre installed, so it is `slow` and skips when `ebook-convert`
is not found.
"""

import pytest

from tests._kfx_introspect import by_type, load_fragments, val
from tests.integration.test_calibre_block_picture_place import _book
from tests.integration.test_calibre_table_rows import (
    _ebook_convert,
    _paragraphs,
    calibre,  # noqa: F401  (fixture)
)
from tests.integration.test_calibre_vertical_writing import _write

pytestmark = [pytest.mark.slow, pytest.mark.integration]


def _img(alt):
    return f'<img src="c.jpg" alt="{alt}" style="width: 14.531ex"/>'


def _span(cls, inner):
    return f'<span style="display: block; text-align: {cls}; text-indent: 0">{inner}</span>'


BODY = (
    "<h1>Chapter</h1><p>V00 A paragraph.</p>"
    f"<p>B01 words {_span('center', _img('B01'))}</p>"
    f"<p>B02 words {_span('left', _img('B02'))}</p>"
    f"<p>B03 words {_span('right', _img('B03'))} after.</p>"
    f"<p>B06 words {_span('center', 'y = ' + _img('B06'))}</p>"
    '<p>FL words <span style="display: block; float: left; width: 100%; '
    f'text-align: center">{_img("FL")}</span> after.</p>'
    "<p>V99 A paragraph.</p>"
)
# A comment before the span (QA's cm M01 on #858 at 1de6c17: the file
# failed to parse, and its chapter was dropped), in a file of its own.
CH2 = f"<h1>M01</h1><p><!-- c -->{_span('center', _img('M01'))}</p>"


@pytest.fixture(scope="module")
def book(calibre):  # noqa: F811
    return _book(calibre, "p851", False, BODY, middle=(CH2, CSS2))


@pytest.mark.parametrize(
    "alt, align", [("B01", "$320"), ("B02", "$59"), ("B03", "$61")]
)
def test_a_block_span_picture_is_a_block_placed_by_the_span(book, alt, align):
    picture, holder = book[alt]
    assert picture.get("$580") == align
    # A block of its own: no paragraph holds it.
    assert holder == {}


def test_words_beside_it_are_a_paragraph_aligned_as_the_span(book):
    _picture, holder = book["B06"]
    assert holder.get("$34") == "$320"


def test_a_comment_before_it_keeps_the_file(book):
    picture, _holder = book["M01"]
    assert picture.get("$580") == "$320"


def test_a_floated_span_stays_in_its_paragraph(book):
    picture, holder = book["FL"]
    assert "$140" in picture
    assert holder != {}


#: QA's findings on #853, each beside a control paragraph without the
#: picture: main's leaf branch writes the paragraph's first line.
CSS2 = (
    "p { text-indent: 1.5em } p.m4 { margin-left: 4em }"
    " p.dc::first-letter { float: left; font-size: 3em }"
    " .neg { margin-left: -1em } a.bc { display: block; text-align: center }"
)
BODY2 = (
    "<h1>Chapter</h1>"
    f'<p class="m4">M4 words {_span("center", _img("M4"))}</p>'
    '<p class="dc">Once DCC words</p>'
    f'<p class="dc">Once DC words {_span("center", _img("DC"))}DCA words after.</p>'
    f'<p class="dc">{_span("center", _img("DCP"))}Once DCP words</p>'
    '<p class="m4"><span class="neg">12</span> NEGC words</p>'
    f'<p class="m4"><span class="neg">12</span> NEG words {_span("center", _img("NEG"))}</p>'
    f'<p>LK a <a class="bc" href="c2.xhtml">{_img("LK")}</a> b</p>'
)


@pytest.fixture(scope="module")
def book2(calibre):  # noqa: F811
    from tests._helpers import decodable_jpeg_of

    tmp, _env, _version = calibre
    epub, kfx = tmp / "p851b.epub", tmp / "p851b.kfx"
    _write(
        epub,
        False,
        CSS2,
        CSS2,
        lang="en",
        ch1=BODY2,
        images=[("c.jpg", decodable_jpeg_of(300, 200))],
    )
    _ebook_convert(calibre, epub, kfx, True)
    paragraphs = {
        t.split(" words")[0]: st for t, st in _paragraphs(kfx) if " words" in t
    }
    return kfx, paragraphs


def _keys(style, *keys):
    return {k: str(style.get(k)) for k in keys}


def test_the_words_take_the_paragraphs_margin_once(book2):
    # QA's C05: 25% where Previewer has 12.5% (4em).
    _kfx, paragraphs = book2
    margin = paragraphs["M4"]["$48"]
    assert (float(str(margin["$307"])), str(margin["$306"])) == (12.5, "$314")


def test_the_words_before_the_picture_keep_the_drop_cap(book2):
    # QA's C03: `::first-letter` floated at 3em.
    _kfx, paragraphs = book2
    keys = ("$125", "$126", "$36")
    assert _keys(paragraphs["Once DC"], *keys) == _keys(paragraphs["Once DCC"], *keys)
    assert "$125" in paragraphs["Once DC"]


@pytest.mark.parametrize("piece", ["DCA", "Once DCP"])
def test_later_words_drop_the_same_initial(book2, piece):
    # The words after the picture, and the words after an opening picture:
    # Previewer writes the paragraph's $125/$126 on every piece (P851d D1,
    # D2); the user chose to match it (2026-12-17).
    _kfx, paragraphs = book2
    keys = ("$125", "$126")
    assert _keys(paragraphs[piece], *keys) == _keys(paragraphs["Once DCC"], *keys)
    assert "$125" in paragraphs[piece]


def test_an_opening_negative_span_folds_into_the_indent(book2):
    # QA's C05: Previewer and main 0.5em, no -1em run.
    _kfx, paragraphs = book2
    assert _keys(paragraphs["12 NEG"], "$36") == _keys(paragraphs["12 NEGC"], "$36")


def test_a_linked_picture_drawn_as_a_block_keeps_its_link(book2):
    # QA's C21: the link was lost.
    kfx, _paragraphs_ = book2
    frags = load_fragments(kfx)
    found = []

    def walk(entries, linked):
        for e in entries:
            if not hasattr(e, "get"):
                continue
            here = linked or "$179" in str(e.get("$142") or "") or "$179" in e
            if str(e.get("$159")) == "$271" and str(e.get("$584")) == "LK":
                found.append(here)
            walk(e.get("$146") or [], here)

    for st in by_type(frags, "$259"):
        walk(val(st)["$146"], False)
    assert found == [True]

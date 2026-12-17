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

from tests.integration.test_calibre_block_picture_place import _book
from tests.integration.test_calibre_table_rows import calibre  # noqa: F401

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


@pytest.fixture(scope="module")
def book(calibre):  # noqa: F811
    return _book(calibre, "p851", False, BODY)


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


def test_a_floated_span_stays_in_its_paragraph(book):
    picture, holder = book["FL"]
    assert "$140" in picture
    assert holder != {}

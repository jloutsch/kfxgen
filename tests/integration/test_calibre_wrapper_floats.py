"""A picture floated by a wrapper further up, through calibre (#845).

Euclid (Gutenberg pg21076) floats its diagrams with a `float: right`
wrapper two levels above the picture, and no width; Kindle Previewer 4.0.6
floats all 206 (probe P845). This checks calibre's computed `float`
reaches the walk up from the picture. Unit tests:
tests/unit/test_wrapper_floats.py.

It needs calibre installed, so it is `slow` and skips when `ebook-convert`
is not found.
"""

import pytest

from tests.integration.test_calibre_block_picture_place import _book
from tests.integration.test_calibre_table_rows import calibre  # noqa: F401

pytestmark = [pytest.mark.slow, pytest.mark.integration]


def _img(alt):
    return f'<img src="c.jpg" alt="{alt}"/>'


BODY = (
    "<h1>Chapter</h1><p>V00 A paragraph.</p>"
    '<div style="float: right; margin-top: 0.5em"><div style="text-align: center">'
    f"<p>\n</p><p>{_img('F01')}</p></div></div><p>F01 text.</p>"
    f'<div style="float: left"><div>{_img("F02")}</div></div><p>F02 text.</p>'
    '<div style="float: right"><div><p>'
    f"{_img('F05')}</p><p>Fig. 5</p></div></div><p>F05 text.</p>"
    "<p>V99 A paragraph.</p>"
)


@pytest.fixture(scope="module")
def book(calibre):  # noqa: F811
    return _book(calibre, "p845", False, BODY)


@pytest.mark.parametrize("alt, side", [("F01", "$61"), ("F02", "$59"), ("F05", None)])
def test_a_picture_floats_with_its_wrapper(book, alt, side):
    picture, _holder = book[alt]
    assert picture.get("$140") == side

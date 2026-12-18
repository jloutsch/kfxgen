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
    '<div style="float: right; width: 30%"><p><a href="#x">'
    f"{_img('Y01')}</a></p></div><p>Y01 text.</p>"
    '<p id="x">V99 A paragraph.</p>'
)


@pytest.fixture(scope="module")
def book(calibre):  # noqa: F811
    return _book(calibre, "p845", False, BODY)


@pytest.mark.parametrize("alt, side", [("F01", "$61"), ("F02", "$59"), ("F05", None)])
def test_a_picture_floats_with_its_wrapper(book, alt, side):
    picture, _holder = book[alt]
    assert picture.get("$140") == side


def test_a_linked_picture_keeps_the_wrappers_floated_box(book, calibre):  # noqa: F811
    # QA's Y01 on #854: written unfloated (#378), the picture leaves the
    # float to main's 30% box around it.
    from tests._kfx_introspect import by_type, load_fragments, val

    picture, _holder = book["Y01"]
    assert picture.get("$140") is None
    frags = load_fragments(calibre[0] / "p845.kfx")
    styles = {str(f.fid): val(f) for f in by_type(frags, "$157")}
    found = []

    def walk(entries, boxes):
        for e in entries:
            if not hasattr(e, "get"):
                continue
            own = styles.get(str(e.get("$157")), {})
            if str(e.get("$159")) == "$271" and str(e.get("$584")) == "Y01":
                found.extend(boxes)
            inner = boxes + ([str(own["$140"])] if "$140" in own else [])
            walk(e.get("$146") or [], inner)

    for st in by_type(frags, "$259"):
        walk(val(st)["$146"], [])
    assert found == ["$61"]

"""A picture floated by a wrapper further up, with nothing else in it (#845).

Euclid (Gutenberg pg21076) floats each of its 206 diagrams as
`<div class="wrapfig-r"><div class="center"><p></p><p><img/></p></div>
</div>`, with no width. #243 floats a picture alone in its floated parent
only, so kfxgen drew these above the text. Kindle Previewer 4.0.6 floats
them all (probe P845 F01-F04, F10). kfxgen floats the picture itself, as
#243 does: a floated box stops the Voyage wrapping text beside it (#382).
A wrapper holding words or another picture as well is left as before.
"""

import pytest

from tests.unit.test_floats import _blocks, _tokens

pytestmark = pytest.mark.unit

CSS = {
    "fr": {"float": "right"},
    "fl": {"float": "left"},
    "w30": {"float": "right", "width": "30%"},
    "center": {"text-align": "center"},
}
IMG = '<img src="a.png" alt="A"/>'
EUCLID = f'<div class="center"><p>\n</p><p>{IMG}</p></div>'


def _floats(body):
    return [side for _size, side in _tokens(_blocks(body, CSS))]


@pytest.mark.parametrize(
    "body, side",
    [
        # P845 F01, F02: Euclid's wrapper, right and left.
        (f'<div class="fr">{EUCLID}</div>', "right"),
        (f'<div class="fl">{EUCLID}</div>', "left"),
        # F03, F04: a <div>, a <p> between.
        (f'<div class="fr"><div>{IMG}</div></div>', "right"),
        (f'<div class="fl"><p>{IMG}</p></div>', "left"),
        # F10: a paragraph of a non-breaking space draws nothing either.
        (f'<div class="fr"><p>\u00a0</p><p>{IMG}</p></div>', "right"),
        # QA's start_above: #243's own parent, holding a line break or an
        # empty anchor beside the picture.
        (f'<p class="fr">{IMG}<br/></p>', "right"),
        (f'<div class="fl"><a id="x"></a>{IMG}</div>', "left"),
        # An anchor with no link around it: not a linked picture (#378).
        (f'<div class="fr"><div><a id="y">{IMG}</a></div></div>', "right"),
        # F09: a floated span in a paragraph's words, a span between.
        (f'<p>words <span class="fr"><span>{IMG}</span></span> more</p>', "right"),
    ],
)
def test_a_picture_floats_with_its_wrapper(body, side):
    assert _floats(body) == [side]


def test_a_wrapper_with_a_width_floats_it_at_that_width():
    # P845 F06: as #243 sizes a picture alone in its floated parent.
    blocks = _blocks(
        f'<div class="w30"><div class="center"><p>{IMG}</p></div></div>', CSS
    )
    assert _tokens(blocks) == [("w=30%", "right")]


@pytest.mark.parametrize(
    "body",
    [
        # F05: a caption beside it. Previewer floats both as one box, which
        # kfxgen doesn't write.
        f'<div class="fr"><div><p>{IMG}</p><p>Fig. 5</p></div></div>',
        # F08: two pictures.
        f'<div class="fr"><div>{IMG}{IMG}</div></div>',
        # QA's drawn_no_svg and drawn_no_table: something else drawn.
        f'<div class="fr"><div>{IMG}<svg xmlns="http://www.w3.org/2000/svg" '
        'width="10" height="10"><rect width="10" height="10"/></svg></div></div>',
        f'<div class="fr"><div>{IMG}<table></table></div></div>',
        # No float anywhere.
        f"<div><div><p>{IMG}</p></div></div>",
    ],
)
def test_a_wrapper_of_more_leaves_it_unfloated(body):
    assert set(_floats(body)) == {None}


def _floated_boxes(node):
    """(side, width) of every floated box anywhere in `node`'s blocks."""
    out = []
    if isinstance(node, dict):
        box = node.get("box") if node.get("type") == "box" else None
        if box and box.get("float"):
            out.append((box["float"], box.get("width")))
        for v in node.values():
            out.extend(_floated_boxes(v))
    elif isinstance(node, (list, tuple)):
        for v in node:
            out.extend(_floated_boxes(v))
    return out


@pytest.mark.parametrize(
    "body",
    [
        # QA's Y01, Y02: a linked picture. The generator writes it
        # unfloated (#378), so the wrapper keeps main's floated box.
        f'<div class="w30"><p><a href="#x">{IMG}</a></p></div>',
        f'<div class="w30"><a href="#x">{IMG}</a></div>',
        # QA's Z01, Z02: in a table cell or a list item (#699).
        f'<table><tr><td><div class="w30"><p>{IMG}</p></div></td></tr></table>',
        f'<table><tr><th><div class="w30"><p>{IMG}</p></div></th></tr></table>',
        f'<ul><li><div class="w30"><p>{IMG}</p></div></li></ul>',
    ],
)
def test_a_picture_written_unfloated_keeps_the_wrappers_box(body):
    blocks = _blocks(body, CSS)
    assert _floated_boxes(blocks) == [("right", 30.0)]
    assert set(_floats(body)) == {None}

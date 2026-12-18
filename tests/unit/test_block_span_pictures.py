"""A picture in a `display: block` span inside a paragraph (#851).

pg33283 writes 649 display equations as
`<p>(11) Differentiate <span class="align-center"><img/></span></p>`, the
span `display: block; text-align: center`. kfxgen kept the picture in the
paragraph's line, at the left; Kindle Previewer 4.0.6 (probe P851, decoded)
splits the paragraph round the span and places the span by its text-align:
its words before, the picture or the span's own paragraph, its words after
without the first-line indent. A span of words alone keeps #233's line
break, and a heading, list item or cell is left whole.
"""

import pytest
from lxml import etree

from kfxgen import converter as _conv
from kfxgen._img_tokens import IMG_TOKEN_RE
from tests.unit.test_drop_caps import FILLER, _drop, _first_letter, _found
from tests.unit.test_drop_caps import _book as _dc_book
from tests.unit.test_drop_caps import _resolver as _dc_resolver
from tests.unit.test_floats import _resolver

pytestmark = pytest.mark.unit

XHTML = "http://www.w3.org/1999/xhtml"
_BLOCK = {"display": "block", "margin-top": "1em", "margin-bottom": "1em"}
CSS = {
    "p": {"display": "block", "text-align": "justify", "text-indent": "1.5em"},
    "ac": {**_BLOCK, "text-align": "center", "text-indent": "0"},
    "al": {**_BLOCK, "text-align": "left"},
    "ar": {**_BLOCK, "text-align": "right"},
    "blk": {"display": "block"},
    "fl": {"display": "block", "float": "left", "width": "100%"},
    "aci": {"text-align": "center"},
}
IMG = '<img src="a.png" alt="A"/>'


def _extract(body):
    root = etree.fromstring(
        f'<html xmlns="{XHTML}"><body>{body}</body></html>'.encode()
    )
    blocks = _conv.extract_blocks_from_html(
        root, style_resolver=_resolver(CSS), base_href="c.xhtml"
    )
    return root, blocks


def _shape(body):
    """(words or "IMG" per picture, align, indent) per block."""
    _root, blocks = _extract(body)
    out = []
    for b in blocks:
        text = IMG_TOKEN_RE.sub("IMG", b.get("text") or "").strip()
        style = b.get("block_style") or {}
        out.append((text, style.get("align"), style.get("indent")))
    return out


INDENT = ("1.5", "$308")


@pytest.mark.parametrize(
    "cls, align", [("ac", "center"), ("al", "left"), ("ar", "right")]
)
def test_a_block_span_picture_splits_the_paragraph(cls, align):
    # P851 B01-B03: the words keep the paragraph's style; the picture is a
    # block of its own, placed by the span's text-align.
    assert _shape(
        f'<p class="p">(11) Differentiate <span class="{cls}">{IMG}</span></p>'
    ) == [
        ("(11) Differentiate", "justify", INDENT),
        ("IMG", align, None),
    ]


def test_the_words_after_the_picture_lose_the_first_line_indent():
    # P851 B05.
    assert _shape(f'<p class="p">before <span class="ac">{IMG}</span> after.</p>') == [
        ("before", "justify", INDENT),
        ("IMG", "center", None),
        ("after.", "justify", None),
    ]


def test_a_paragraph_opening_with_the_picture_indents_no_words():
    # P851 B07 with words after: none of them start the paragraph's first
    # line, so none takes its indent.
    assert _shape(f'<p class="p"><span class="ac">{IMG}</span> after.</p>') == [
        ("IMG", "center", None),
        ("after.", "justify", None),
    ]


def test_words_beside_the_picture_are_the_spans_own_paragraph():
    # P851 B06 and B10: the span's words and pictures, one centred paragraph.
    assert _shape(f'<p class="p">beside <span class="ac">y = {IMG}</span></p>') == [
        ("beside", "justify", INDENT),
        ("y = IMG", "center", None),
    ]
    assert _shape(f'<p class="p">two <span class="ac">{IMG}{IMG}</span></p>') == [
        ("two", "justify", INDENT),
        ("IMGIMG", "center", None),
    ]


def test_a_nested_picture_and_a_div_paragraph_split_too():
    # P851 B14 and B16.
    assert _shape(
        f'<p class="p">nested <span class="ac"><span>{IMG}</span></span></p>'
    ) == [
        ("nested", "justify", INDENT),
        ("IMG", "center", None),
    ]
    assert _shape(f'<div class="p">div <span class="ac">{IMG}</span></div>') == [
        ("div", "justify", INDENT),
        ("IMG", "center", None),
    ]


@pytest.mark.parametrize(
    "body",
    [
        # Words alone: #233's line break in one paragraph.
        '<p class="p">verse <span class="ac">a line</span></p>',
        # Floated: pg65580's illustrations, in Previewer's book a floated
        # box in the paragraph.
        f'<p class="p">floated <span class="fl">{IMG}</span> on</p>',
        # Not drawn as a block (P851 B13).
        f'<p class="p">inline <span class="aci">{IMG}</span></p>',
        # Inside a link: the paragraph is still walked as words.
        f'<p class="p">linked <a href="#x"><span class="ac">{IMG}</span></a></p>',
        # A heading, a list item and a cell stay whole.
        f'<h2 class="p">heading <span class="ac">{IMG}</span></h2>',
        f'<ul><li class="p">item <span class="ac">{IMG}</span></li></ul>',
        f'<table><tr><td class="p">cell <span class="ac">{IMG}</span></td></tr></table>',
    ],
)
def test_other_block_spans_stay_in_their_paragraph(body):
    assert len(_shape(body)) == 1


def test_a_linked_block_span_keeps_its_line_breaks():
    # Inside a link the paragraph is walked as words: renamed to a <div>
    # there, the span lost #233's line breaks ("linked IMG after").
    assert _shape(
        f'<p class="p">linked <a href="#x"><span class="ac">{IMG}</span></a> after</p>'
    ) == [("linked\nIMG\nafter", "justify", INDENT)]


def test_a_box_of_paragraphs_keeps_its_loose_words_as_they_were():
    # A <div> holding a paragraph too is a container: its loose words take
    # only its alignment, as before (#757); only the picture is split out.
    assert _shape(
        f'<div class="p">loose <span class="ac">{IMG}</span><p>para</p></div>'
    ) == [
        ("loose", "justify", None),
        ("IMG", "center", None),
        ("para", None, None),
    ]


def test_the_spans_get_their_tags_back():
    # The tree is calibre's: a Stylizer built on it later must still match
    # `span.ac`.
    root, _blocks = _extract(f'<p class="p">x <span class="ac">{IMG}</span></p>')
    assert [
        etree.QName(e).localname for e in root.iter() if e.get("class") == "ac"
    ] == ["span"]


_LEAF_CSS = {
    **CSS,
    "m4": {"display": "block", "margin-left": "4em", "text-indent": "1.5em"},
    "m23": {"display": "block", "margin-left": "3em", "margin-right": "3em"},
    "neg": {"margin-left": "-1em"},
    "m1": {"display": "block", "margin-left": "1em", "text-indent": "0"},
    "neg2": {"margin-left": "-2em"},
    "dc": {"float": "left", "font-size": "3em"},
    "bc": {"display": "block", "text-align": "center"},
}


def _first_piece(body):
    """The first block's style keys a first line carries, and its spans."""
    root = etree.fromstring(
        f'<html xmlns="{XHTML}"><body>{body}</body></html>'.encode()
    )
    blocks = _conv.extract_blocks_from_html(
        root, style_resolver=_resolver(_LEAF_CSS), base_href="c.xhtml"
    )
    style = blocks[0]["block_style"]
    out = {k: style.get(k) for k in ("indent", "drop_cap")}
    # A share of the page: 4em and 12.5% are the same margin (1em = 12pt
    # of 384pt), and the carried one is written in %.
    for k in ("margin_left", "margin_right"):
        out[k] = round(_conv._page_share(style.get(k)), 4)
    return out, blocks[0]["spans"]


@pytest.mark.parametrize(
    "cls, words",
    [
        # QA's C05: a 4em margin, written twice (25% for 12.5%).
        ("m4", "words"),
        # QA's C08: both sides, twice.
        ("m23", "words"),
        # QA's C05: an opening span's -1em folds into the indent (#781).
        ("m4", '<span class="neg">12</span> words'),
        # QA's F3_no_margin_arg: -2em in a 1em margin is clamped to -1em,
        # which needs the paragraph's own margin.
        ("m1", '<span class="neg2">12</span> words'),
        # QA's C04: a floated initial stays a drop cap (#240).
        ("p", '<span class="dc">O</span>nce words'),
    ],
)
def test_the_words_before_the_picture_are_the_paragraphs_first_line(cls, words):
    # As the same paragraph without the picture writes them: main's leaf
    # branch.
    split = _first_piece(f'<p class="{cls}">{words} <span class="ac">{IMG}</span></p>')
    whole = _first_piece(f'<p class="{cls}">{words}</p>')
    assert split == whole


_DC_CSS = {"ac": {"display": "block", "text-align": "center"}}


def _drops(tmp_path, body, first):
    """Each block of words' (lines, characters) drop, in the KFX written,
    and each picture's: P851d's cases."""
    resolver = _dc_resolver(_DC_CSS, {"dc": first})
    found = _found(_dc_book(tmp_path, FILLER + body, resolver))
    return {
        text.strip(): _drop(style)
        for text, (style, _runs) in found.items()
        if not text.startswith("Main")
    }


@pytest.mark.parametrize(
    "body, words, n",
    [
        # P851d D1, D3: every piece of words, the paragraph's drop.
        (
            f'<p class="dc">One <span class="ac">{IMG}</span>two</p>',
            ["One", "two"],
            1,
        ),
        (
            f'<p class="dc">One <span class="ac">{IMG}</span>two '
            f'<span class="ac">{IMG}</span>three</p>',
            ["One", "two", "three"],
            1,
        ),
        # QA's D01 on #853: a quote-led initial is 2 characters, and the
        # later piece drops 2 too.
        (
            f'<p class="dc">\u201cOne <span class="ac">{IMG}</span>two</p>',
            ["\u201cOne", "two"],
            2,
        ),
        # D2: the words after an opening picture hold the first letter.
        (
            f'<p class="dc"><span class="ac">{IMG}</span>Once words</p>',
            ["Once words"],
            1,
        ),
    ],
)
def test_every_piece_of_words_drops_the_paragraphs_initial(tmp_path, body, words, n):
    # Previewer writes the paragraph's $125/$126 on every piece (P851d);
    # the user chose to match it (2026-12-17).
    drops = _drops(tmp_path, body, _first_letter())
    assert {w: drops.get(w) for w in words} == {w: (3, n) for w in words}


def test_a_raised_initial_is_not_repeated(tmp_path):
    # P851d D7: a first letter not floated drops nothing, here or later.
    first = {"font-size": "3em"}
    drops = _drops(
        tmp_path, f'<p class="dc">One <span class="ac">{IMG}</span>two</p>', first
    )
    assert (drops.get("One"), drops.get("two")) == (None, None)


def test_a_linked_picture_drawn_as_a_block_keeps_its_link():
    # QA's C21: the <a> renamed to a <div> lost its link.
    root = etree.fromstring(
        f'<html xmlns="{XHTML}"><body><p class="p">a <a class="bc" href="#x">{IMG}</a>'
        " b</p></body></html>".encode()
    )
    blocks = _conv.extract_blocks_from_html(
        root, style_resolver=_resolver(_LEAF_CSS), base_href="c.xhtml"
    )
    assert len(blocks) == 1
    assert any("#x" in str(span) for span in blocks[0]["spans"])


def test_a_blockquote_is_split_too():
    assert _shape(
        f'<blockquote class="p">quoted <span class="ac">{IMG}</span></blockquote>'
    ) == [
        ("quoted", "justify", INDENT),
        ("IMG", "center", None),
    ]

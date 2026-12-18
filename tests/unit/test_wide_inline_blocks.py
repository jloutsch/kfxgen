"""An inline element set `inline-block` at half the line's width or more
(#855).

Linux Voice writes each line of a code listing as
`<code class="code">` inside a paragraph, the code `display: inline-block;
width: 96%` with a light fill. kfxgen ran the lines together as one
paragraph of words; Kindle Previewer 4.0.6 (probe P855, decoded) writes
each as a block of its own, a box when it is filled or bordered (C01-C05,
C10, C12-C17). Narrower ones (C06, 40%) share a line, Previewer's table row
(#785, parked); px and em widths (C07-C08) Previewer writes partly as
blocks, partly as words, and kfxgen leaves them inline.
"""

import pytest
from lxml import etree

from kfxgen import converter as _conv
from tests.unit.test_floats import _resolver

pytestmark = pytest.mark.unit

XHTML = "http://www.w3.org/1999/xhtml"
LV = {
    "display": "inline-block",
    "width": "96%",
    "background-color": "rgb(220, 220, 255)",
    "padding-left": "5px",
    "padding-right": "5px",
}


def _css(**widths):
    css = {"p": {"display": "block"}, "lv": LV}
    for name, width in widths.items():
        css[name] = {"display": "inline-block", "width": width}
    return css


def _blocks(body, css):
    root = etree.fromstring(
        f'<html xmlns="{XHTML}"><body>{body}</body></html>'.encode()
    )
    return _conv.extract_blocks_from_html(
        root, style_resolver=_resolver(css), base_href="c.xhtml"
    )


def _shape(body, css=None):
    """(type, words, fill) per block."""
    out = []
    for b in _blocks(body, css or _css()):
        fill = (b.get("box") or {}).get("background")
        out.append((b.get("type"), (b.get("text") or "").strip(), fill))
    return out


FILL = 0xFFDCDCFF


def _lines(tag="code", cls="lv", n=2):
    return " ".join(f'<{tag} class="{cls}">x = {i}</{tag}>' for i in range(1, n + 1))


def test_each_code_line_is_a_filled_box_of_its_own():
    # P855 C01: Linux Voice's listing as it is.
    assert _shape(
        f'<p class="p">a</p><p class="p">{_lines()}</p><p class="p">b</p>'
    ) == [
        (None, "a", None),
        ("box", "x = 1", FILL),
        ("box", "x = 2", FILL),
        (None, "b", None),
    ]


@pytest.mark.parametrize("tag", ["code", "span", "kbd"])
def test_any_inline_tag_so_set_is_a_block(tag):
    # P855 C12: a <span> as a <code>.
    assert [s[1] for s in _shape(f'<p class="p">{_lines(tag)}</p>')] == [
        "x = 1",
        "x = 2",
    ]


def test_a_single_line_is_a_box():
    # P855 C13.
    assert _shape(f'<p class="p">{_lines(n=1)}</p>') == [("box", "x = 1", FILL)]


@pytest.mark.parametrize("width", ["50%", "60%", "96%", "100%"])
def test_half_the_line_or_more_is_a_block(width):
    # P855 C02-C05, C16-C17: one block per line, unfilled.
    assert _shape(f'<p class="p">{_lines(cls="w")}</p>', _css(w=width)) == [
        (None, "x = 1", None),
        (None, "x = 2", None),
    ]


@pytest.mark.parametrize("width", ["40%", "49.9%", "20em", "300px", "auto", None])
def test_narrower_or_not_a_share_of_the_line_stays_in_the_words(width):
    # P855 C06 (#785), C07-C08.
    css = _css(w=width) if width else {**_css(), "w": {"display": "inline-block"}}
    assert _shape(f'<p class="p">{_lines(cls="w")}</p>', css) == [
        (None, "x = 1 x = 2", None)
    ]


def test_display_inline_with_a_width_stays_in_the_words():
    # P855 C11: a width draws nothing on an inline element.
    css = {**_css(), "w": {"display": "inline", "width": "96%"}}
    assert _shape(f'<p class="p">{_lines(cls="w")}</p>', css) == [
        (None, "x = 1 x = 2", None)
    ]


def test_words_round_the_lines_are_paragraphs_of_their_own():
    # P855 C10. Previewer runs the last line into the words after it; in a
    # browser the 96% box leaves them a line of their own, as kfxgen does.
    assert _shape(f'<p class="p">type {_lines()} then press Enter.</p>') == [
        (None, "type", None),
        ("box", "x = 1", FILL),
        ("box", "x = 2", FILL),
        (None, "then press Enter.", None),
    ]


@pytest.mark.parametrize("holder", ["div", "blockquote"])
def test_in_a_div_or_blockquote(holder):
    # P855 C20-C21.
    assert [s[:2] for s in _shape(f"<{holder}>{_lines()}</{holder}>")] == [
        ("box", "x = 1"),
        ("box", "x = 2"),
    ]


def test_a_link_so_set_is_left_alone():
    # A link renamed was lost (QA's C21 on #853).
    css = {**_css(), "w": {"display": "inline-block", "width": "96%"}}
    body = (
        '<p class="p"><a class="w" href="#x">one</a> <a class="w" href="#y">two</a></p>'
    )
    assert [s[1] for s in _shape(body, css)] == ["one two"]


def test_a_floated_one_is_left_alone():
    css = {**_css(), "w": {"display": "inline-block", "width": "96%", "float": "left"}}
    assert [s[1] for s in _shape(f'<p class="p">{_lines(cls="w")}</p>', css)] == [
        "x = 1 x = 2"
    ]


@pytest.mark.parametrize("tag", ["div", "p"])
def test_a_block_tag_keeps_its_own_handling(tag):
    # #780's rule: a <div> drawn inline with a width stays a block already.
    assert not _conv._line_share(tag, {"display": "inline-block", "width": "96%"})
    assert _conv._line_share("span", {"display": "inline-block", "width": "96%"}) == 96


@pytest.mark.parametrize("width", ["50%", "80%", "92%"])
def test_narrower_than_93_between_words_stays_in_the_words(width):
    # QA's WA, WB, WE91-92, K09 and K14 on #858: Previewer keeps it inline.
    body = 'a <code class="w">x = 1</code> b'
    for holder in ("p", "blockquote"):
        assert _shape(f"<{holder}>{body}</{holder}>", _css(w=width)) == [
            (None, "a x = 1 b", None)
        ]


@pytest.mark.parametrize(
    "body",
    [
        'a <code class="w">x = 1</code>',  # QA's WF50: words before only
        '<code class="w">x = 1</code> b',  # WG: words after only
        'x<code class="w">x = 1</code>',  # WI
        'a <b>bold</b> <code class="w">x = 1</code>',  # words in an element
        '<br/>a <code class="w">x = 1</code>',  # words after a line break
        '<code class="w">x = 1</code><b></b> b',  # words after an element
    ],
)
def test_words_on_either_side_keep_it_in_the_words(body):
    assert len(_shape(f"<p>{body}</p>", _css(w="80%"))) == 1


def test_at_93_or_more_words_beside_it_dont_keep_it():
    # QA's WE93: Previewer splits it.
    assert [
        s[1] for s in _shape('<p>a <code class="w">x = 1</code> b</p>', _css(w="93%"))
    ] == [
        "a",
        "x = 1",
        "b",
    ]


@pytest.mark.parametrize(
    "body",
    [
        '<code class="w">x = 1</code><br/>b',  # QA's WH: a <br/> ends its line
        'a<br/><code class="w">x = 1</code>',
        '<div class="p">a</div><code class="w">x = 1</code>',
    ],
)
def test_a_line_break_or_block_ends_the_words_beside_it(body):
    css = {**_css(), "w": {**LV, "width": "50%"}}
    assert ("box", "x = 1", FILL) in _shape(f"<div>{body}</div>", css)


def test_a_named_anchor_so_set_stays_in_the_words():
    # QA's K16: Previewer keeps `<a class="w96" id>` inline.
    css = {**_css(), "w": {"display": "inline-block", "width": "96%"}}
    body = '<p class="p">a <a class="w" id="n">one</a> b</p>'
    assert [s[1] for s in _shape(body, css)] == ["a one b"]


def test_vertical_text_is_left_alone():
    # QA's KV1: Previewer keeps 96% lines in vertical text inline.
    css = {**_css(), "v": {"writing-mode": "vertical-rl"}}
    root = etree.fromstring(
        f'<html xmlns="{XHTML}"><body class="v"><p class="p">{_lines()}</p></body></html>'.encode()
    )
    blocks = _conv.extract_blocks_from_html(
        root, style_resolver=_resolver(css), base_href="c.xhtml"
    )
    assert [b["text"] for b in blocks] == ["x = 1 x = 2"]


def _drops(body, holder_css=None):
    """(words, drop cap) per block, a box's from its own paragraph."""
    from tests.unit.test_drop_caps import _resolver as with_first

    css = {**_css(), "dc": holder_css or {"display": "block"}}
    res = with_first(css, {"dc": {"float": "left", "font-size": "3em"}})
    root = etree.fromstring(
        f'<html xmlns="{XHTML}"><body>{body}</body></html>'.encode()
    )
    out = []
    for b in _conv.extract_blocks_from_html(
        root, style_resolver=res, base_href="c.xhtml"
    ):
        inner = (b.get("blocks") or [b])[0]
        out.append(
            (inner["text"].strip(), (inner.get("block_style") or {}).get("drop_cap"))
        )
    return out


def test_boxes_alone_in_a_drop_cap_paragraph_drop_their_initial():
    # QA's K06 on #858: Previewer writes the paragraph's $125/$126 on each.
    assert _drops(f'<p class="dc">{_lines()}</p>') == [("x = 1", 1), ("x = 2", 1)]


def test_a_box_among_words_drops_its_initial_as_they_do():
    # QA's K07 on #858.
    body = f'<p class="dc">Once a {_lines(n=1)} b</p>'
    assert _drops(body) == [("Once a", 1), ("x = 1", 1), ("b", 1)]


@pytest.mark.parametrize("width", ["50%", "80%"])
def test_lines_alone_side_by_side_are_each_a_block(width):
    # QA's WC and WJ on #858: no words beside either, both split, both
    # filled. As <span>s: the first, renamed before the second was looked
    # at, counted as words beside it.
    css = {**_css(), "w": {**LV, "width": width}}
    assert _shape(f'<p class="p">{_lines("span", "w")}</p>', css) == [
        ("box", "x = 1", FILL),
        ("box", "x = 2", FILL),
    ]


def test_only_a_paragraph_drops_its_boxes_initials():
    # As a <div> or <blockquote> has no drop cap of its own (#240): the
    # resolver reads `::first-letter` on a <p> only.
    for holder in ("div", "blockquote"):
        body = f'<{holder} class="dc">{_lines()}</{holder}>'
        assert _drops(body) == [("x = 1", None), ("x = 2", None)]


def test_a_block_picture_span_drops_no_initial():
    # #851 left pictures without one; this PR doesn't change it.
    span = {"display": "block"}
    body = '<p class="dc">Once a <span class="pic">cap <img src="i.png"/></span> b</p>'
    from tests.unit.test_drop_caps import _resolver as with_first

    css = {**_css(), "dc": {"display": "block"}, "pic": span}
    res = with_first(css, {"dc": {"float": "left", "font-size": "3em"}})
    root = etree.fromstring(
        f'<html xmlns="{XHTML}"><body>{body}</body></html>'.encode()
    )
    blocks = _conv.extract_blocks_from_html(
        root, style_resolver=res, base_href="c.xhtml"
    )
    pic = [b for b in blocks if "cap" in (b.get("text") or "")]
    assert pic and all(not (b.get("block_style") or {}).get("drop_cap") for b in pic)

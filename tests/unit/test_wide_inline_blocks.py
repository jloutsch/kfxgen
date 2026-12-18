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
    assert not _conv._fills_its_line(tag, {"display": "inline-block", "width": "96%"})
    assert _conv._fills_its_line("span", {"display": "inline-block", "width": "96%"})

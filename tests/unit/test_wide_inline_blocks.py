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


def _drops(body, holder_css=None, more=None):
    """(words, drop cap) per block, a box's from its own paragraph."""
    from tests.unit.test_drop_caps import _resolver as with_first

    css = {**_css(), "dc": holder_css or {"display": "block"}, **(more or {})}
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


@pytest.mark.parametrize(
    "space, later",
    [(v, None) for v in ("pre-wrap", "pre", "pre-line", "nowrap")]
    + [("normal", 1), (None, 1)],
)
def test_after_an_initial_inside_the_first_box(monkeypatch, space, later):
    # QA's V01-V19, X50-X57 on #858: Previewer drops no letter after the
    # first box when its white-space isn't normal (E859 E01; device-seen, D1),
    # and every later piece's own when it is (K06).
    monkeypatch.setitem(LV, "white-space", space)
    assert _drops(f'<p class="dc">{_lines(n=3)} b</p>') == [
        ("x = 1", 1),
        ("x = 2", later),
        ("x = 3", later),
        ("b", later),
    ]


def test_a_later_boxs_white_space_doesnt_matter():
    # X54, X55.
    css = {"display": "inline-block", "width": "96%"}
    for first, second, later in (("pre-wrap", "normal", None), ("normal", "pre", 1)):
        body = (
            f'<p class="dc"><code class="{first}">x1</code>'
            f'<code class="{second}">x2</code></p>'
        )
        more = {c: {**css, "white-space": c} for c in (first, second)}
        assert _drops(body, more=more) == [("x1", 1), ("x2", later)]


@pytest.mark.parametrize(
    "body, words",
    [
        # T05, T06: not the box's, where an element inside it holds the letter.
        ('<code class="no"><b class="pre">x1</b></code>', ["x1", "x2"]),
        ('<code class="no"><i/><!-- c --><b class="pre">x1</b></code>', ["x1", "x2"]),
        ('<code class="pre-box"><b class="no-text">x1</b></code>', ["x1", "x2"]),
        # After an empty element or a comment, the letter is still the box's.
        ('<code class="pre"><i class="no-text"/>x1</code>', ["x1", "x2"]),
        ('<code class="pre"><!-- c -->x1</code>', ["x1", "x2"]),
        # A no-break space isn't the letter (QA's Y10).
        ('\u00a0<code class="pre">x1</code>', ["x1", "x2"]),
        # T01: words first.
        ('<b class="pre">Once</b> ', ["Once", "x2"]),
        ('<i class="no-text"/><b class="no-text">Once</b> ', ["Once", "x2"]),
    ],
)
def test_the_first_letters_own_white_space_decides(body, words):
    box = {"display": "inline-block", "width": "96%"}
    more = {
        "no": {**box, "white-space": "normal"},
        "pre-box": {**box, "white-space": "pre-wrap"},
        "pre": {**box, "white-space": "pre-wrap"},
        "no-text": {"white-space": "normal"},
    }
    later = None if 'class="pre">' in body else 1
    found = _drops(f'<p class="dc">{body}<code class="no">x2</code></p>', more=more)
    assert found == [(words[0], 1), (words[1], later)]


def test_the_paragraphs_own_words_first_have_its_white_space():
    # T01: the letter is in the <p> itself, whatever follows it.
    holder = {"display": "block", "white-space": "pre-wrap"}
    plain = {"i": {"white-space": "normal"}}
    body = f'<p class="dc">Once <i class="i">a</i> {_lines(n=1)}</p>'
    assert _drops(body, holder, plain) == [("Once a", 1), ("x = 1", None)]


@pytest.mark.parametrize("space, later", [("pre-wrap", None), ("normal", 1)])
def test_after_a_span_initial_inside_the_first_box(monkeypatch, space, later):
    # E859 E03, E04; QA's R12, R13.
    monkeypatch.setitem(LV, "white-space", space)
    from tests.unit.test_drop_caps import _resolver as with_first

    # The span's is inherited from the box, which this resolver doesn't do.
    cap = {"float": "left", "font-size": "3em", "white-space": space}
    css = {**_css(), "cap": cap}
    box = '<code class="lv"><span class="cap">O</span>nce</code>'
    root = etree.fromstring(
        f'<html xmlns="{XHTML}"><body><p class="p">{box}{_lines(n=1)} b</p>'
        "</body></html>".encode()
    )
    out = []
    for b in _conv.extract_blocks_from_html(
        root, style_resolver=with_first(css), base_href="c.xhtml"
    ):
        inner = (b.get("blocks") or [b])[0]
        drop = (inner.get("block_style") or {}).get("drop_cap")
        out.append((inner["text"].strip(), drop))
    assert out == [("Once", 1), ("x = 1", later), ("b", later)]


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


@pytest.mark.parametrize(
    "body",
    [
        '<p class="p"><!-- c --><code class="lv">x = 1</code><!-- c --></p>',
        '<p class="p">a <!-- c --><code class="lv">x = 1</code></p>',
    ],
)
def test_a_comment_before_a_box_keeps_the_file(body):
    # QA's R11 and M03 on #858: itertext() on the comment raised, and calibre
    # left the whole file out of the book.
    assert ("box", "x = 1", FILL) in _shape(body)


def test_a_comment_before_a_picture_span_keeps_the_file():
    # QA's M01 and M02 on #858: the same fault, on main, for #851's spans.
    css = {**_css(), "pic": {"display": "block"}}
    body = '<p class="p">a <!-- c --><span class="pic"><img src="i.png"/></span> b</p>'
    assert [s[1] for s in _shape(body, css)][::2] == ["a", "b"]


@pytest.mark.parametrize(
    "picture",
    [
        '<img src="i.png"/>',
        '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>',
        '<span><img src="i.png"/></span>',
    ],
)
def test_a_picture_beside_a_box_keeps_it_in_the_paragraph(picture):
    # QA's R17 on #858: Previewer and main keep both inline, the picture at
    # its own size.
    css = {**_css(), "w": {**LV, "width": "80%"}}
    shape = _shape(f'<p class="p">{picture}<code class="w">x = 1</code></p>', css)
    assert len(shape) == 1 and shape[0][0] is None, shape
    assert shape[0][1].endswith("x = 1")


@pytest.mark.parametrize(
    "body",
    [
        '<code class="w">x = 1</code> <em>words after</em>',
        '<em>words before</em> <code class="w">x = 1</code>',
    ],
)
def test_words_inside_an_element_beside_it_keep_it_in_the_words(body):
    # QA's surviving mutants fol_text_off and pre_text_off on #858.
    assert len(_shape(f"<p>{body}</p>", _css(w="80%"))) == 1


def test_a_box_in_a_drop_cap_paragraph_holding_a_block_drops_nothing():
    # QA's surviving mutant leaf_any_holder: such a paragraph isn't split
    # round its boxes (#851), so none of its pieces takes the initial.
    body = f'<p class="dc">Lead <div class="p">block</div>{_lines(n=1)}</p>'
    assert _drops(body) == [("Lead", None), ("block", None), ("x = 1", None)]


def test_a_lone_span_initial_goes_into_the_first_box():
    # QA's R14 on #858: Previewer writes the "O" as an entry of its own, which
    # the Paperwhite draws apart from its word (D3, user-seen 2026-12-22). The
    # user chose D1's look: the "O" opens the first box, whose initial it is.
    from tests.unit.test_drop_caps import _resolver as with_first

    css = {**_css(), "cap": {"float": "left", "font-size": "3em"}}
    body = f'<p class="p"><span class="cap">O</span>{_lines()}</p>'
    root = etree.fromstring(
        f'<html xmlns="{XHTML}"><body>{body}</body></html>'.encode()
    )
    out = []
    for b in _conv.extract_blocks_from_html(
        root, style_resolver=with_first(css), base_href="c.xhtml"
    ):
        inner = (b.get("blocks") or [b])[0]
        out.append((inner["text"], (inner.get("block_style") or {}).get("drop_cap")))
    assert out == [("Ox = 1", 1), ("x = 2", 1)]


_CAP = '<span class="cap">O</span>'
_BOX = '<code class="lv">nce</code>'


@pytest.mark.parametrize(
    "body, moved",
    [
        (f'<p class="p">{_CAP}{_BOX} b</p>', "Once"),
        # Whitespace between them is one space, as main writes it (QA's review
        # of 47dd777): "A long line" isn't "Along line".
        (f'<p class="p"> {_CAP} {_BOX} b</p>', "O nce"),
        (
            '<p class="p"><span class="cap">A</span>\n<code class="lv">long</code></p>',
            "A long",
        ),
        # A comment or processing instruction isn't between them (as R11).
        (f'<p class="p">{_CAP}<!-- c -->{_BOX}</p>', "Once"),
        (f'<p class="p">{_CAP}\n<!-- c -->\n{_BOX}</p>', "O nce"),
        (f'<p class="p">{_CAP}<!-- c -->\n{_BOX}</p>', "O nce"),
        # One space, not the whitespace as written: a pre-wrap box keeps it.
        (f'<p class="p">{_CAP}\n  <code class="pw">nce</code></p>', "O nce"),
        # An empty anchor isn't the initial, and stays where it is (QA's
        # review of 8d91116).
        (f'<p class="p"><a id="a"></a>{_CAP}{_BOX}</p>', "Once"),
        (f'<p class="p">{_CAP}<a id="a"></a>{_BOX}</p>', "Once"),
        # Whitespace held in an empty element between them counts (QA's
        # review of 1de6c17): main writes "O\u00a0nce".
        (f'<p class="p">{_CAP}<span>\u00a0</span>{_BOX}</p>', "O nce"),
        (f'<p class="p"><!-- c -->{_CAP}<?pi x?>{_BOX}</p>', "Once"),
        # Whitespace before the initial isn't between them.
        (f'<p class="p">\n <!-- c -->\n{_CAP}{_BOX}</p>', "Once"),
        # A box opening on an element: the "O" goes before it.
        (f'<p class="p">{_CAP}<code class="lv"><b>nce</b> x</code></p>', "Once x"),
        # Each case where the "O" stays: words before it, after it, or more
        # than one element; not floated left; not a <p>; a picture.
        (f'<p class="p">a {_CAP}{_BOX}</p>', None),
        (f'<p class="p">{_CAP}n<code class="lv">ce</code></p>', None),
        (f'<p class="p">{_CAP}<!-- c -->n<code class="lv">ce</code></p>', None),
        (f'<p class="p"><img src="i.png"/>{_CAP}{_BOX}</p>', None),
        # A line break between them is the author's: it stays (QA's D33).
        (f'<p class="p">{_CAP}<br/>{_BOX}</p>', None),
        (f'<p class="p">{_CAP}<b>n</b><code class="lv">ce</code></p>', None),
        (f'<p class="p"><span>O</span>{_BOX}</p>', None),
        (f'<p class="p"><span class="right">O</span>{_BOX}</p>', None),
        (f"<div>{_CAP}{_BOX}</div>", None),
        (f'<p class="p"><span class="cap"><img src="i.png"/></span>{_BOX}</p>', None),
        (f'<p class="p">{_CAP}<span class="pic"><img src="i.png"/></span></p>', None),
    ],
)
def test_the_page_is_put_back(body, moved):
    from tests.unit.test_drop_caps import _resolver as with_first

    css = {**_css(), "cap": {"float": "left", "font-size": "3em"}}
    css["right"] = {"float": "right", "font-size": "3em"}
    css["pw"] = {**css["lv"], "white-space": "pre-wrap"}
    css["pic"] = {"display": "block"}
    root = etree.fromstring(
        f'<html xmlns="{XHTML}"><body>{body}</body></html>'.encode()
    )
    before = etree.tostring(root)
    blocks = _conv.extract_blocks_from_html(
        root, style_resolver=with_first(css), base_href="c.xhtml"
    )
    assert etree.tostring(root) == before
    found = [
        ((b.get("blocks") or [b])[0]["text"].strip(), (b.get("blocks") or [b])[0])
        for b in blocks
    ]
    texts = [t for t, _b in found]
    if moved:
        first = next(b for t, b in found if t == moved)
        assert (first.get("block_style") or {}).get("drop_cap") == 1
        # Words in the box are written as they are, the space included.
        assert first["text"].strip() == moved, first["text"]
    else:
        # The box keeps its own words: none lost or joined.
        box = root.find(f".//{{{XHTML}}}code")
        assert box is None or box.text in texts, texts


def test_a_lone_initial_of_a_split_paragraph_is_written_dropped(tmp_path):
    # An "O" alone before a picture: the generator writes no drop cap for a
    # paragraph of only its initial (#240), except for a piece of a split
    # paragraph (QA's R14 on #858, before D3 moved a box's into it).
    from tests.unit.test_drop_caps import FILLER, _book, _drop, _found
    from tests.unit.test_drop_caps import _resolver as with_first

    css = {**_css(), "cap": {"float": "left", "font-size": "3em"}}
    css["pic"] = {"display": "block"}
    pic = '<span class="pic"><img src="i.png"/></span>'
    body = FILLER + f'<p class="p"><span class="cap">O</span>{pic}nce a</p>'
    found = _found(_book(tmp_path, body, with_first(css)))
    assert _drop(found["O"][0]) == (3, 1)
    # At the paragraph's size, as Previewer writes it: its three lines are
    # the text's, not the 3em initial's (device-seen on #858, D3).
    assert float(found["O"][0]["$16"]["$307"] if "$16" in found["O"][0] else 1) == 1


def test_a_div_opening_on_a_floated_span_drops_no_initial():
    # Only a <p> takes an initial (#240), split round its boxes or not.
    from tests.unit.test_drop_caps import _resolver as with_first

    css = {**_css(), "cap": {"float": "left", "font-size": "3em"}}
    body = f'<div><span class="cap">O</span>nce a {_lines(n=1)}</div>'
    root = etree.fromstring(
        f'<html xmlns="{XHTML}"><body>{body}</body></html>'.encode()
    )
    blocks = _conv.extract_blocks_from_html(
        root, style_resolver=with_first(css), base_href="c.xhtml"
    )
    assert [(b.get("blocks") or [b])[0]["text"] for b in blocks] == ["Once a", "x = 1"]
    assert not any(
        ((b.get("blocks") or [b])[0].get("block_style") or {}).get("drop_cap")
        for b in blocks
    )

"""A CSS border on words inside a paragraph (#859).

Kindle Previewer 4.0.6 (probes B859 and E859, decoded) writes it, with the
padding inside it, on one run over the element's whole text; what is bold,
italic or linked inside is layered on that run (B24, G07). kfxgen wrote
neither, so a bordered box in a sentence showed as plain words.
"""

import pytest
from lxml import etree

from kfxgen import converter as _conv
from kfxgen.inline_style import bidi_of
from tests.unit.test_drop_caps import FILLER, _blocks, _book, _found, _resolver

pytestmark = pytest.mark.unit

BLACK = "rgb(0, 0, 0)"


def _sides(top, right=None, bottom=None, left=None):
    """border-* properties from (style, calibre points, colour) per side."""
    out = {}
    for side, spec in zip(
        ("top", "right", "bottom", "left"),
        (top, right or top, bottom or top, left or top),
    ):
        for prop, value in zip(("style", "width", "color"), spec):
            out[f"border-{side}-{prop}"] = value
    return out


NONE = ("none", 0, BLACK)
ALL = _sides(("solid", 0.72, BLACK))
BOX = {"display": "inline", **ALL}


def _runs(tmp_path, inner, css, tag="p"):
    """[(text, {key: value})] for each run of "a INNER z"."""
    css = {"i": {"display": "inline", "font-style": "italic"}, **css}
    body = FILLER + f"<{tag}>a {inner} z</{tag}>"
    found = _found(_book(tmp_path, body, _resolver(css)))
    ((_style, runs),) = [v for k, v in found.items() if k.startswith("a ")]
    return [(t, {str(k): v for k, v in st.items()}) for t, st in runs]


def _pt(value):
    return float(value["$307"]), str(value["$306"])


def test_a_bordered_run_is_written_with_its_border(tmp_path):
    # B01.
    ((text, style),) = _runs(tmp_path, '<span class="b">one two</span>', {"b": BOX})
    assert text == "one two"
    assert _pt(style["$93"]) == (0.45, "$318")
    assert str(style["$88"]) == "$328"
    assert "$83" not in style


def test_a_colour_and_one_side(tmp_path):
    # B07: the bottom side alone, dotted and green.
    sides = _sides(NONE, bottom=("dotted", 1.44, "rgb(0, 136, 0)"))
    css = {"b": {"display": "inline", **sides}}
    ((_text, style),) = _runs(tmp_path, '<span class="b">one</span>', css)
    assert _pt(style["$96"]) == (0.9, "$318")
    assert str(style["$91"]) == "$331"
    assert int(style["$86"]) == 0xFF008800
    assert not {"$93", "$88", "$94", "$95", "$97"} & set(style)


def test_bold_and_italic_inside_stay_in_one_box(tmp_path):
    # B24: three runs of words, one box round them all.
    inner = '<span class="b">one <i class="i">two</i> three</span>'
    runs = _runs(tmp_path, inner, {"b": BOX})
    assert [t for t, st in runs if "$93" in st] == ["one two three"]
    assert [t for t, st in runs if "$12" in st and "$93" not in st] == ["two"]


def test_a_box_inside_a_box(tmp_path):
    # B25.
    inner = '<span class="b">one <span class="b">two</span> three</span>'
    runs = _runs(tmp_path, inner, {"b": BOX})
    assert [t for t, st in runs if "$93" in st] == ["one two three", "two"]


def test_two_boxes_side_by_side_stay_two(tmp_path):
    # Q01's two <kbd>.
    inner = '<span class="b">one</span><span class="b">two</span>'
    runs = _runs(tmp_path, inner, {"b": BOX})
    assert [t for t, st in runs if "$93" in st] == ["one", "two"]


def test_its_padding_is_in_its_own_ems(tmp_path):
    # G12: 8px is 3.6pt whatever the run's size, 0.15 of a 2em run's em.
    pads = {f"padding-{s}": "8px" for s in ("top", "right", "bottom")}
    css = {"b": {**BOX, "font-size": "2em", **pads, "padding-left": "0.5em"}}
    ((_text, style),) = _runs(tmp_path, '<span class="b">one</span>', css)
    assert {k: _pt(style[k]) for k in ("$52", "$53", "$54", "$55")} == {
        "$52": (0.15, "$308"),
        "$53": (0.5, "$308"),
        "$54": (0.15, "$308"),
        "$55": (0.15, "$308"),
    }


def test_a_percentage_padding_stays_one(tmp_path):
    # G02.
    css = {"b": {**BOX, "padding-left": "5%"}}
    ((_text, style),) = _runs(tmp_path, '<span class="b">one</span>', css)
    assert _pt(style["$53"]) == (5.0, "$314")
    assert "$52" not in style


def test_padding_without_a_border_is_not_written(tmp_path):
    css = {"b": {"display": "inline", "padding-left": "1em"}}
    assert _runs(tmp_path, '<span class="b">one</span>', css) == []


def test_its_language_and_direction_are_on_the_same_run(tmp_path):
    # G08.
    inner = '<span class="b" dir="rtl" lang="fr">one</span>'
    ((_text, style),) = _runs(tmp_path, inner, {"b": BOX})
    assert {"$93", "$682", "$674", "$10"} <= set(style)


def test_in_a_heading(tmp_path):
    # H01.
    runs = _runs(tmp_path, '<span class="b">one</span>', {"b": BOX}, tag="h2")
    assert [t for t, st in runs if "$93" in st] == ["one"]


@pytest.mark.parametrize(
    "css",
    [
        {"display": "inline", **_sides(("none", 0.72, BLACK))},  # B20
        {"display": "inline", **_sides(("hidden", 0.72, BLACK))},  # B21
        {"display": "inline", **_sides(("solid", 0, BLACK))},  # B19
        {"display": "inline", **_sides(("solid", 0.72, "transparent"))},  # B30
        {**BOX, "float": "left"},  # G15, E07: a container of its own, or none
        {**BOX, "float": "right"},
        {"display": "block", **ALL},  # G03: a block's own box
    ],
    ids=["none", "hidden", "zero", "transparent", "left", "right", "block"],
)
def test_no_border_to_draw_on_the_run(css):
    blocks = _blocks('<p>a <span class="b">one</span> z</p>', _resolver({"b": css}))
    flags = [f for b in blocks for _s, _n, fl in b["spans"] for f in fl]
    assert not [f for f in flags if bidi_of(f)]


LINE = {"display": "inline", **_sides(NONE, bottom=("solid", 0.72, "rgb(204, 0, 0)"))}


def _bordered(tmp_path, inner, css):
    css = {"b": css}
    return [
        t
        for t, st in _runs(tmp_path, inner, css)
        if {"$93", "$94", "$95", "$96", "$97"} & set(st)
    ]


@pytest.mark.parametrize(
    "inner",
    [
        '<a class="b" href="#z">one <b>two</b></a>',  # J01, J07, N10
        '<a class="b" href="http://example.com/">one</a>',  # J10
        '<a href="#z"><span class="b">one</span></a>',  # R01
        '<span class="b"><a href="#z">one</a></span>',  # R02
        '<span class="b"><b><a href="#z">one</a></b></span>',  # R12
    ],
    ids=["own", "web", "inside", "round", "deep"],
)
def test_a_line_under_exactly_a_links_words_is_not_drawn(tmp_path, inner):
    # Previewer gives it a colour that shows nothing, as the Kindle
    # underlines links itself.
    assert _bordered(tmp_path, inner + '<i id="z"/>', LINE) == []


def test_side_and_top_padding_dont_bring_the_line_back(tmp_path):
    # S01-S03, S05, S09: only a padding below the words does.
    pads = {f"padding-{s}": "0.2em" for s in ("top", "left", "right")}
    inner = '<a class="b" href="#z">one</a><i id="z"/>'
    assert _bordered(tmp_path, inner, {**LINE, **pads}) == []


def test_a_hidden_line_leaves_the_link_and_its_box_one_run(tmp_path):
    # As K01: the line round them is gone, not left as a run with the link
    # alone and the box on a second.
    inner = '<span class="b"><a class="box" href="#z">one</a></span><i id="z"/>'
    ((text, style),) = _runs(tmp_path, inner, {"b": LINE, "box": BOX})
    assert text == "one"
    assert "$93" in style and "$96" not in style


def test_a_direction_on_the_same_run_stays(tmp_path):
    inner = '<a class="b" dir="rtl" href="#z">one</a><i id="z"/>'
    runs = _runs(tmp_path, inner, {"b": LINE})
    assert [t for t, st in runs if "$682" in st] == ["one"]
    assert not [t for t, st in runs if "$96" in st]


@pytest.mark.parametrize(
    "css",
    [
        BOX,  # J04
        {**LINE, **{k: v for k, v in BOX.items() if "top" in k}},  # N01
        {"display": "inline", **_sides(("solid", 0.72, BLACK), bottom=NONE)},  # N03
        {**LINE, "padding-bottom": "1px"},  # N07, S04, S06
    ],
    ids=["all", "top-bottom", "no-bottom", "padded"],
)
def test_a_links_other_borders_are_drawn(tmp_path, css):
    inner = '<a class="b" href="#z">one</a><i id="z"/>'
    assert _bordered(tmp_path, inner, css) == ["one"]


@pytest.mark.parametrize(
    "inner",
    [
        '<a class="b">one</a>',  # N11
        '<a class="b" id="n">one</a>',  # N12
        '<a href="#z"><span class="b">one</span> two</a><i id="z"/>',  # R04
        '<a href="#z">two <span class="b">one</span></a><i id="z"/>',
    ],
    ids=["no-href", "named", "a-links-start", "a-links-end"],
)
def test_a_line_under_words_that_are_not_just_a_link_is_drawn(tmp_path, inner):
    assert _bordered(tmp_path, inner, LINE) == ["one"]


def test_a_line_under_a_link_and_more_is_drawn(tmp_path):
    # R03.
    inner = '<span class="b">two <a href="#z">one</a></span><i id="z"/>'
    assert _bordered(tmp_path, inner, LINE) == ["two one"]


@pytest.mark.parametrize(
    "marks, sides",
    [
        ({}, {"top": 1.0, "left": 2.0}),
        # A vertical file's paddings are in a block's slots (#247): the left
        # slot holds the top side's, the top slot the right side's.
        ({_conv._V_AUTHOR: ""}, {"right": 1.0, "top": 2.0}),
        # Not those of a vertical element in a horizontal block there.
        ({_conv._V_AUTHOR: "", _conv._VERTICAL: "1"}, {"top": 1.0, "left": 2.0}),
    ],
    ids=["horizontal", "vertical", "vertical-in-horizontal"],
)
def test_its_padding_is_on_its_own_sides(marks, sides):
    css = {
        "border-sides": [("solid", 0.72, BLACK)] * 4,
        "padding-sides": ("1em", "0", "0", "2em"),
        "font-size": 16,
    }
    padding = _conv._inline_layer(etree.Element("span", marks), css)["padding"]
    assert {side: n for side, n in padding if n} == sides

"""A chapter opening with a table that prints its title keeps the table as
written, with no heading of kfxgen's, as Kindle Previewer 4.0.3 prints it
(#470). The title cut left an empty cell where the title was, or ate the
rows that spelled it."""

import pytest

from tests.unit.test_native_generator import (
    _box_block,
    _chapter_texts,
    _para,
    _table_block,
)

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("blocks", "title", "texts"),
    [
        # QA's shapes: a row holding the title and more, and a title spelled
        # over rows. Every cell stays, and kfxgen prints no heading.
        (
            lambda: [_table_block([["Chapter Four", "S4 page twelve"]])],
            "Chapter Four",
            ["Chapter Four", "S4 page twelve"],
        ),
        (
            lambda: [_table_block([["Chapter"], ["Eight"], ["S8 row three"]])],
            "Chapter Eight",
            ["Chapter", "Eight", "S8 row three"],
        ),
        # An empty spacer row above the title's row: its cell holds no text
        # entry (#480).
        (
            lambda: [_table_block([[""], ["Chapter Four", "S4 page twelve"]])],
            "Chapter Four",
            ["Chapter Four", "S4 page twelve"],
        ),
        # A table that is the title alone stays too.
        (
            lambda: [_table_block([["Chapter Nine"]]), _para("Body.")],
            "Chapter Nine",
            ["Chapter Nine", "Body."],
        ),
        # A box opening with such a table, as a table alone: a row, a title
        # spelled over rows, and the title alone (#344's shapes).
        (
            lambda: [_box_block([_table_block([["Chapter Ten", "x"]])])],
            "Chapter Ten",
            ["Chapter Ten", "x"],
        ),
        (
            lambda: [
                _box_block([_table_block([["The"], ["Harbour"], ["A quiet morning."]])])
            ],
            "The Harbour",
            ["The", "Harbour", "A quiet morning."],
        ),
        (
            lambda: [_box_block([_table_block([["One"]]), _para("Text.")])],
            "One",
            ["One", "Text."],
        ),
    ],
    ids=[
        "row",
        "split-rows",
        "spacer-row",
        "title-alone",
        "boxed",
        "boxed-split",
        "boxed-alone",
    ],
)
def test_a_table_printing_the_title_is_kept_whole(tmp_path, blocks, title, texts):
    assert _chapter_texts(tmp_path, blocks(), title=title) == texts


NBSP = "\xa0"


@pytest.mark.parametrize(
    ("blocks", "title", "texts"),
    [
        (
            lambda n: [_table_block([[NBSP]] * n + [["Chapter Four"]]), _para("Body.")],
            "Chapter Four",
            ["Chapter Four", "Body."],
        ),
        (
            lambda n: [
                _table_block([[NBSP]] * n + [["Chapter"], ["Eight"]]),
                _para("Body."),
            ],
            "Chapter Eight",
            ["Chapter", "Eight", "Body."],
        ),
        (
            lambda n: [
                _box_block(
                    [_table_block([[NBSP]] * n + [["Chapter Ten"]]), _para("Text.")]
                )
            ],
            "Chapter Ten",
            ["Chapter Ten", "Text."],
        ),
        # A row holding the title and more: only the first row with words
        # is read for it, so one spacer was enough to hide it.
        (
            lambda n: [
                _table_block([[NBSP]] * n + [["Chapter Four", "S4 page twelve"]])
            ],
            "Chapter Four",
            ["Chapter Four", "S4 page twelve"],
        ),
        (
            lambda n: [
                _box_block(
                    [
                        _table_block(
                            [[NBSP]] * n + [["The"], ["Harbour"], ["A quiet morning."]]
                        )
                    ]
                )
            ],
            "The Harbour",
            ["The", "Harbour", "A quiet morning."],
        ),
    ],
    ids=["row", "split-rows", "boxed", "row-and-more", "boxed-split"],
)
@pytest.mark.parametrize("spacers", [1, 2, 3, 5])
def test_rows_of_only_a_no_break_space_dont_hide_the_title(
    tmp_path, blocks, title, texts, spacers
):
    # Spacer rows of `&#160;` above the title print nothing, but they were
    # read as lines of the title: past 3 lines, or 2 before a title split
    # over 2 rows, the title went unseen and kfxgen printed its heading
    # above the table's own (#827).
    assert _chapter_texts(tmp_path, blocks(spacers), title=title) == texts


@pytest.mark.parametrize(
    "spacer",
    ["\u200b", "\ufeff", "\xa0\u200b", "* * *"],
    ids=["zero-width-space", "byte-order-mark", "nbsp-and-zero-width", "asterisks"],
)
@pytest.mark.parametrize(
    ("spacers", "title_row"),
    [(3, ["Chapter Four"]), (1, ["Chapter Four", "S4 page twelve"])],
    ids=["row", "row-and-more"],
)
def test_rows_with_no_letter_or_digit_dont_hide_the_title(
    tmp_path, spacer, spacers, title_row
):
    # A row holds words only with a letter or digit in it, as the title is
    # compared: zero-width characters, which strip() keeps, and a row of
    # asterisks are no line of the title either (#828 review).
    blocks = [_table_block([[spacer]] * spacers + [title_row]), _para("Body.")]
    texts = _chapter_texts(tmp_path, blocks, title="Chapter Four")
    assert not [t for t in texts if t.startswith("H:")]
    assert texts.count("Chapter Four") == 1


@pytest.mark.parametrize("spacers", [0, 1, 3])
def test_a_title_row_with_a_blank_first_cell_is_read_whole(tmp_path, spacers):
    # Every cell of a row is read for its words: a title row whose first
    # cell is blank is no spacer (#828 review).
    blocks = [
        _table_block([[NBSP]] * spacers + [[NBSP, "Chapter Four"]]),
        _para("Body."),
    ]
    assert _chapter_texts(tmp_path, blocks, title="Chapter Four") == [
        "Chapter Four",
        "Body.",
    ]


def test_a_row_of_only_digits_is_a_line_of_the_title(tmp_path):
    # A number is a word of the title: "Chapter" and "4" in rows of their
    # own spell "Chapter 4", after spacer rows too (#828 review).
    blocks = [_table_block([[NBSP], ["Chapter"], ["4"]]), _para("Body.")]
    assert _chapter_texts(tmp_path, blocks, title="Chapter 4") == [
        "Chapter",
        "4",
        "Body.",
    ]


@pytest.mark.parametrize(
    ("blocks", "texts"),
    [
        # A table that doesn't print the title: kfxgen's heading above it.
        (
            lambda: [_table_block([["Name", "Age"]])],
            ["H:The Harbour", "Name", "Age"],
        ),
        # A paragraph holding the title before a table: cut as before.
        (
            lambda: [_para("The Harbour"), _table_block([["a", "b"]])],
            ["H:The Harbour", "a", "b"],
        ),
    ],
    ids=["other-table", "paragraph-first"],
)
def test_other_openings_are_unchanged(tmp_path, blocks, texts):
    assert _chapter_texts(tmp_path, blocks()) == texts


@pytest.mark.parametrize(
    ("title", "rows"),
    [
        ("* * *", [["* * *"]]),
        ("* * *", [[NBSP], ["* * *"]]),
        ("\u2014", [["\u2014"]]),
        ("\xa7", [["\xa7"]]),
    ],
    ids=["asterisks", "asterisks-after-spacer", "em-dash", "section-sign"],
)
def test_a_title_with_no_letter_or_digit_prints_once_from_its_table(
    tmp_path, title, rows
):
    # A row with no letter or digit is no line of a worded title (#827), but
    # it can be the whole of a title that has none: the table prints it, and
    # kfxgen no heading of its own (#830).
    blocks = [_table_block(rows), _para("Body.")]
    assert _chapter_texts(tmp_path, blocks, title=title) == [title, "Body."]


def test_a_table_of_spacers_under_an_empty_title_is_kept():
    # No title to print and nothing in the table but spacer rows: the table
    # stays as the book has it, and no heading is written (#824).
    from kfxgen.native_generator import NativeKFXGenerator

    blocks = [_table_block([[NBSP], [NBSP]]), _para("Body.")]
    gen = NativeKFXGenerator()
    gen._resolved_image_refs = set()
    gen.image_resources = {}
    chunks = gen._build_chapter_content(
        [
            {
                "title": "",
                "text": "\n\n".join(b["text"] for b in blocks),
                "blocks": blocks,
            }
        ]
    )["all_chunks"]
    assert [c.get("node") for c in chunks if c.get("type") == "open"][:1] == ["table"]
    assert [
        c["text"] for c in chunks if c.get("type") == "text" and c["text"].strip()
    ] == ["Body."]


@pytest.mark.parametrize(
    ("rows", "texts"),
    [
        # The first row with words isn't the title: kfxgen's heading, though
        # a later row prints it.
        (
            [["Name", "Age"], ["Chapter Four"]],
            ["H:Chapter Four", "Name", "Age", "Chapter Four", "Body."],
        ),
        # Nothing but spacer rows: no row prints the title, so kfxgen does.
        ([[NBSP], [NBSP]], ["H:Chapter Four", "Body."]),
        # The title and more, after a blank first cell: read past its
        # leading space, as one row (#830 review of the row read).
        (
            [[NBSP, "Chapter Four", "S4 page twelve"]],
            ["Chapter Four", "S4 page twelve", "Body."],
        ),
    ],
    ids=["worded-row-first", "spacers-only", "blank-first-cell-and-more"],
)
def test_the_title_row_is_the_first_row_with_words(tmp_path, rows, texts):
    blocks = [_table_block(rows), _para("Body.")]
    assert _chapter_texts(tmp_path, blocks, title="Chapter Four") == texts

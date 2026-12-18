"""Code lines set `inline-block` at 96% width, through calibre (#855).

Linux Voice's listings: each line a `<code class="code">` in one
paragraph, `display: inline-block; width: 96%` with a light fill. Kindle
Previewer 4.0.6 (probe P855 C01, decoded) writes each line as a filled
`$270` box holding the line; kfxgen ran them into one paragraph. This
checks calibre's computed `display` and `width` reach the plugin. Unit
tests: tests/unit/test_wide_inline_blocks.py.

It needs calibre installed, so it is `slow` and skips when `ebook-convert`
is not found.
"""

import pytest

from tests._kfx_introspect import by_type, load_fragments, val
from tests.integration.test_calibre_table_rows import (
    _ebook_convert,
    calibre,  # noqa: F401  (fixture)
)
from tests.integration.test_calibre_vertical_writing import _write

pytestmark = [pytest.mark.slow, pytest.mark.integration]

CSS = (
    ".code { background-color: rgb(220, 220, 255); display: inline-block;"
    " width: 96%; padding-left: 5px; padding-right: 5px; white-space: pre-wrap }"
    " .plain { display: inline-block; width: 96% }"
    " .keep { white-space: pre-wrap }"
    " .narrow { display: inline-block; width: 40% }"
    " .half { display: inline-block; width: 50%; background-color: #e0e0e0 }"
    " .dc::first-letter { float: left; font-size: 3em }"
    " .cap { float: left; font-size: 3em }"
)
BODY = (
    "<h1>Chapter</h1><p>V00 A paragraph.</p>"
    '<p><code class="code">L1 import x</code> <code class="code">L2 x.run()</code></p>'
    '<p><span class="narrow">N1 one</span> <span class="narrow">N2 two</span></p>'
    '<p>H1a before <span class="half">H1 wide</span> H1b after</p>'
    '<p class="dc"><code class="code">D1 first</code><code class="code">D2 next</code></p>'
    '<p class="dc"><code class="plain">E1 first</code><code class="plain">E2 next</code></p>'
    '<p class="dc keep"><code class="plain">F1 first</code>'
    '<code class="plain">F2 next</code></p>'
    '<p><!-- c --><code class="code">C1 after a comment</code></p>'
    '<p><span class="cap">O</span><code class="code">nce S1</code>'
    '<code class="code">S2 next</code></p>'
    "<p>V99 A paragraph.</p>"
)


@pytest.fixture(scope="module")
def entries(calibre):  # noqa: F811
    """[(text or None, own style, parent's style)] in storyline order."""
    tmp, _env, _version = calibre
    epub, kfx = tmp / "p855.epub", tmp / "p855.kfx"
    _write(epub, False, CSS, CSS, lang="en", ch1=BODY)
    _ebook_convert(calibre, epub, kfx, True)
    frags = load_fragments(kfx)
    styles = {str(f.fid): val(f) for f in by_type(frags, "$157")}
    content = {
        str(val(f)["name"]): list(val(f)["$146"]) for f in by_type(frags, "$145")
    }
    out = []

    def style(e):
        own = styles.get(str(e.get("$157")), {}) if e is not None else {}
        return {str(k): v for k, v in own.items() if str(k) != "$173"}

    def walk(items, parent):
        for e in items:
            if not hasattr(e, "get"):
                continue
            ref = e.get("$145")
            text = None
            if ref is not None:
                text = str(content[str(ref["name"])][int(ref["$403"])])
            out.append((text, style(e), style(parent)))
            walk(e.get("$146") or [], e)

    for st in by_type(frags, "$259"):
        walk(val(st)["$146"], None)
    return out


@pytest.mark.parametrize("line", ["L1 import x", "L2 x.run()"])
def test_each_code_line_is_its_own_filled_box(entries, line):
    found = [(own, parent) for text, own, parent in entries if text == line]
    assert len(found) == 1, [t for t, _o, _p in entries]
    _own, box = found[0]
    assert int(box.get("$70")) == 0xFFDCDCFF


def test_narrow_ones_stay_in_one_paragraph(entries):
    # #785, parked: Previewer writes these as a table row.
    assert any(text == "N1 one N2 two" for text, _o, _p in entries)


def test_a_half_width_box_between_words_stays_in_them(entries):
    # QA's K09 on #858: Previewer keeps a 50-92% box among words inline.
    assert any(text == "H1a before H1 wide H1b after" for text, _o, _p in entries)


def test_the_initial_inside_the_first_box_drops_there_only(entries):
    # QA's K06 on #858, and E859 E01: the second box has no large letter.
    styles = {text: own for text, own, _p in entries}
    assert int(styles["D1 first"].get("$125")) == 3
    assert "$125" not in styles["D2 next"]


def test_with_normal_white_space_the_later_box_drops_too(entries):
    # QA's K06 and V05 on #858; X57: pre-wrap inherited from the <p> counts.
    styles = {text: own for text, own, _p in entries}
    assert [t for t in ("E1 first", "E2 next") if "$125" in styles[t]] == [
        "E1 first",
        "E2 next",
    ]
    assert "$125" in styles["F1 first"] and "$125" not in styles["F2 next"]


def test_a_comment_before_a_box_keeps_the_file(entries):
    # QA's R11 on #858: calibre left the whole file out of the book.
    texts = [t for t, _o, _p in entries]
    assert "V00 A paragraph." in texts and "C1 after a comment" in texts


@pytest.mark.parametrize("line", ["O", "nce S1", "S2 next"])
def test_a_span_initial_before_boxes_drops_on_each_piece(entries, line):
    # QA's R14 on #858: Previewer writes $125=3 on the "O" and on each box.
    own = next(own for text, own, _p in entries if text == line)
    assert int(own.get("$125")) == 3, own


def test_the_lone_initial_is_at_the_text_size(entries):
    # Seen on the Paperwhite (#858, D3): 3 lines at 3em, not 3 lines of text.
    own = next(own for text, own, _p in entries if text == "O")
    assert float(own["$16"]["$307"] if "$16" in own else 1) == 1

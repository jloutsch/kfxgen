"""
Unit tests for NativeKFXGenerator.

Tests the core KFX generation pipeline including fragment building,
content chunking, and position ID management.
"""

import os
from pathlib import Path
import pprint
import sys
import tempfile
from unittest.mock import MagicMock

import pytest


# Add plugin directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "plugin"))

from kfxgen.native_generator import NativeKFXGenerator  # noqa: E402
from kfxgen.kfxlib_minimal.ion import IS, IonBLOB  # noqa: E402

from tests._helpers import MINIMAL_JPEG  # noqa: E402


def _png_bytes(w, h):
    """A real PNG of the given size, so the generator reads true dimensions."""
    import struct
    import zlib

    raw = b"".join(b"\x00" + b"\xff\xff\xff" * w for _ in range(h))

    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c))

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


from tests._kfx_introspect import (  # noqa: E402
    by_type,
    iter_entries,
    load_fragments,
    val,
    walk_for_key,
)


class TestNativeGeneratorInit:
    """Test generator initialization."""

    def test_init(self):
        gen = NativeKFXGenerator()
        assert gen.next_entity_id == 349
        assert gen.fragments == []

    def test_position_constants(self):
        gen = NativeKFXGenerator()
        # The exact values may shift across releases (5.3.1 widened
        # SECTION_POS_BASE from 10000 to 100000). What matters is the
        # invariant: the section range starts above the content range so
        # they never overlap.
        assert gen.CONTENT_POS_BASE == 1000
        assert gen.SECTION_POS_BASE > gen.CONTENT_POS_BASE


class TestGenerateFullBook:
    """Test full book generation."""

    def test_minimal_book(self):
        gen = NativeKFXGenerator()
        chapters = [
            {"title": "Chapter 1", "text": "Hello world."},
        ]
        with tempfile.NamedTemporaryFile(suffix=".kfx", delete=False) as f:
            path = f.name
        try:
            gen.generate_full_book(
                title="Test Book",
                author="Test Author",
                chapters=chapters,
                output_path=path,
            )
            assert os.path.isfile(path)
            assert os.path.getsize(path) > 0
        finally:
            os.unlink(path)

    def test_multi_chapter_book(self):
        gen = NativeKFXGenerator()
        chapters = [
            {
                "title": "Chapter 1",
                "text": "First chapter content.\n\nSecond paragraph.",
            },
            {"title": "Chapter 2", "text": "Second chapter content."},
            {"title": "Chapter 3", "text": "Third chapter content."},
        ]
        with tempfile.NamedTemporaryFile(suffix=".kfx", delete=False) as f:
            path = f.name
        try:
            gen.generate_full_book(
                title="Multi Chapter",
                author="Author",
                chapters=chapters,
                output_path=path,
            )
            assert os.path.isfile(path)
            assert os.path.getsize(path) > 100
        finally:
            os.unlink(path)

    def test_metadata_params(self):
        gen = NativeKFXGenerator()
        chapters = [{"title": "Ch1", "text": "Content."}]
        with tempfile.NamedTemporaryFile(suffix=".kfx", delete=False) as f:
            path = f.name
        try:
            gen.generate_full_book(
                title="Test",
                author="Author",
                chapters=chapters,
                output_path=path,
                language="fr",
                publisher="TestPress",
                issue_date="2025-06-15",
            )
            assert os.path.isfile(path)
        finally:
            os.unlink(path)


class TestPerParagraphChunking:
    """Test that per-paragraph chunking produces correct structure."""

    def test_paragraphs_become_separate_chunks(self):
        gen = NativeKFXGenerator()
        chapters = [
            {
                "title": "Test",
                "text": "Test\n\nParagraph one.\n\nParagraph two.\n\nParagraph three.",
            },
        ]
        result = gen._build_chapter_content(chapters)
        # Title + 3 paragraphs = 4 chunks (Phase 4b: chunks are typed dicts)
        assert len(result["all_chunks"]) == 4
        texts = [c["text"] for c in result["all_chunks"] if c["type"] == "text"]
        assert texts == ["Test", "Paragraph one.", "Paragraph two.", "Paragraph three."]

    def test_empty_paragraphs_skipped(self):
        gen = NativeKFXGenerator()
        chapters = [
            {"title": "Test", "text": "Test\n\nPara one.\n\n\n\nPara two."},
        ]
        result = gen._build_chapter_content(chapters)
        assert len(result["all_chunks"]) == 3  # title + 2 paragraphs

    def test_position_ids_no_overlap(self):
        gen = NativeKFXGenerator()
        chapters = [
            {
                "title": f"Ch{i}",
                "text": f"Ch{i}\n\n" + "\n\n".join(f"Para {j}." for j in range(50)),
            }
            for i in range(10)
        ]
        result = gen._build_chapter_content(chapters)
        max_content_pos = max(result["chunk_positions"])
        min_section_pos = min(result["section_positions"])
        assert max_content_pos < min_section_pos, (
            f"Content positions ({max_content_pos}) overlap with section positions ({min_section_pos})"
        )

    @pytest.mark.unit
    def test_blocks_title_prefix_stripped_no_duplicate(self):
        # When blocks[0].text equals the chapter title, the title must appear
        # exactly once across all chunks (heading chunk only, not also as body).
        gen = NativeKFXGenerator()
        chapters = [
            {
                "title": "Chapter 1",
                "text": "Chapter 1\n\nbody",
                "blocks": [
                    {"text": "Chapter 1", "spans": []},
                    {"text": "body", "spans": []},
                ],
            }
        ]
        result = gen._build_chapter_content(chapters)
        texts = [c["text"] for c in result["all_chunks"] if c["type"] == "text"]
        assert texts.count("Chapter 1") == 1, f"Title duplicated in chunks: {texts}"
        assert texts == ["Chapter 1", "body"]

    @pytest.mark.unit
    def test_blocks_heading_opening_with_the_title_keeps_its_span(self):
        # A heading "Chapter 1 italic" under the label "Chapter 1" prints
        # whole, its italic run where the book has it (#481).
        from kfxgen.inline_style import FLAG_ITALIC

        gen = NativeKFXGenerator()
        chapters = [
            {
                "title": "Chapter 1",
                "text": "Chapter 1 italic\n\nbody",
                "blocks": [
                    {
                        "text": "Chapter 1 italic",
                        "spans": [(10, 6, {FLAG_ITALIC})],
                        "heading": True,
                    },
                    {"text": "body", "spans": []},
                ],
            }
        ]
        result = gen._build_chapter_content(chapters)
        texts = [c["text"] for c in result["all_chunks"] if c["type"] == "text"]
        assert texts == ["Chapter 1 italic", "body"]
        spans = result["all_chunks"][0].get("spans", [])
        assert len(spans) == 1, f"Expected one span on the heading, got: {spans}"
        s, length, flags = spans[0]
        assert s == 10, f"Span start should stay 10, got {s}"
        assert length == 6, f"Rebased span length should be 6, got {length}"
        assert FLAG_ITALIC in flags, f"Expected FLAG_ITALIC in flags, got {flags}"


class TestBuildFragment157:
    """Test style fragment building."""

    pytestmark = pytest.mark.unit

    def test_default_line_height(self):
        gen = NativeKFXGenerator()
        from kfxgen.kfxlib_minimal.ion import IS, IonDecimal

        frag = gen.build_fragment_157(entity_name="test_style")
        # Line height should be 1.0 — matches reference Calibre KFX Output and KP
        # pipeline (avg 0.98–1.07 in real-book corpus). Higher values inflated
        # body text and made Kindle line-spacing settings unresponsive.
        lh_value = frag.value[IS("$42")]
        assert lh_value[IS("$307")] == IonDecimal("1.0")

    def test_default_text_align_is_justify(self):
        gen = NativeKFXGenerator()
        from kfxgen.kfxlib_minimal.ion import IS

        frag = gen.build_fragment_157(entity_name="test_align")
        # $321 = justify (flush both edges, like a printed book).
        # $320 = center, $59 = left, $61 = right — never the body default.
        assert frag.value[IS("$34")] == IS("$321")

    def test_margin_top(self):
        gen = NativeKFXGenerator()
        from kfxgen.kfxlib_minimal.ion import IS

        frag = gen.build_fragment_157(entity_name="s_mt", margin_top=2.0)
        assert IS("$46") in frag.value

    def test_no_margin_top_by_default(self):
        gen = NativeKFXGenerator()
        from kfxgen.kfxlib_minimal.ion import IS

        frag = gen.build_fragment_157(entity_name="s_no_mt")
        assert IS("$46") not in frag.value

    def test_bold(self):
        gen = NativeKFXGenerator()
        from kfxgen.kfxlib_minimal.ion import IS

        frag = gen.build_fragment_157(entity_name="s_bold", bold=True)
        assert frag.value[IS("$13")] == IS("$361")

    def test_underline(self):
        gen = NativeKFXGenerator()
        from kfxgen.kfxlib_minimal.ion import IS

        frag = gen.build_fragment_157(entity_name="s_ul", underline=True)
        assert frag.value[IS("$23")] == IS("$328")

    def test_italic_sets_font_style(self):
        from kfxgen.kfxlib_minimal.ion import IS

        gen = NativeKFXGenerator()
        frag = gen.build_fragment_157(entity_name="s_it", italic=True)
        assert frag.value[IS("$12")] == IS("$382")

    def test_no_italic_by_default(self):
        from kfxgen.kfxlib_minimal.ion import IS

        gen = NativeKFXGenerator()
        frag = gen.build_fragment_157(entity_name="s_plain")
        assert IS("$12") not in frag.value

    def test_align_overrides_text_align(self):
        from kfxgen.kfxlib_minimal.ion import IS

        gen = NativeKFXGenerator()
        assert gen.build_fragment_157(entity_name="sa", align="center").value[
            IS("$34")
        ] == IS("$320")
        assert gen.build_fragment_157(entity_name="sb", align="left").value[
            IS("$34")
        ] == IS("$59")
        assert gen.build_fragment_157(entity_name="sc", align="right").value[
            IS("$34")
        ] == IS("$61")

    def test_align_default_is_justify(self):
        from kfxgen.kfxlib_minimal.ion import IS

        gen = NativeKFXGenerator()
        assert gen.build_fragment_157(entity_name="sd").value[IS("$34")] == IS("$321")

    def test_text_indent_sets_36_and_omits_padding(self):
        from kfxgen.kfxlib_minimal.ion import IS, IonDecimal

        gen = NativeKFXGenerator()
        frag = gen.build_fragment_157(entity_name="si", text_indent=("1.5", "$308"))
        ind = frag.value[IS("$36")]
        assert ind[IS("$307")] == IonDecimal("1.5")
        assert ind[IS("$306")] == IS("$308")
        assert IS("$47") not in frag.value  # padding-top suppressed

    def test_no_text_indent_keeps_default(self):
        from kfxgen.kfxlib_minimal.ion import IS, IonDecimal

        gen = NativeKFXGenerator()
        frag = gen.build_fragment_157(entity_name="sj")
        ind = frag.value[IS("$36")]
        assert ind[IS("$307")] == IonDecimal("0")
        assert IS("$47") in frag.value  # padding-top present by default (non-heading)

    def test_margin_left_overrides_48(self):
        from kfxgen.kfxlib_minimal.ion import IS, IonDecimal

        gen = NativeKFXGenerator()
        frag = gen.build_fragment_157(entity_name="sml", margin_left=("2", "$308"))
        ml = frag.value[IS("$48")]
        assert ml[IS("$307")] == IonDecimal("2")
        assert ml[IS("$306")] == IS("$308")

    def test_margin_right_emits_50(self):
        from kfxgen.kfxlib_minimal.ion import IS, IonDecimal

        gen = NativeKFXGenerator()
        frag = gen.build_fragment_157(entity_name="smr", margin_right=("1", "$308"))
        mr = frag.value[IS("$50")]
        assert mr[IS("$307")] == IonDecimal("1")
        assert mr[IS("$306")] == IS("$308")

    def test_margins_default_byte_stable(self):
        from kfxgen.kfxlib_minimal.ion import IS, IonDecimal

        gen = NativeKFXGenerator()
        frag = gen.build_fragment_157(entity_name="smd")
        ml = frag.value[IS("$48")]
        assert ml[IS("$307")] == IonDecimal("0.5")
        assert ml[IS("$306")] == IS("$314")
        assert IS("$50") not in frag.value


class TestStyleSharing:
    """Issue #5: $157 styles must be shared globally, not cloned per chapter.

    Identical attribute fingerprints across chapters should produce one
    style fragment, not N copies named s0, s1, s2, ...
    """

    def _generate(self, chapters):
        gen = NativeKFXGenerator()
        with tempfile.NamedTemporaryFile(suffix=".kfx", delete=False) as f:
            path = f.name
        gen.generate_full_book(
            title="Test Book",
            author="Test Author",
            chapters=chapters,
            output_path=path,
        )
        return path

    def test_styles_shared_across_chapters(self, load_kfx_fragments):
        """Ten chapters with uniform attributes produce exactly 3 $157 styles.

        Expected: one body style (font_size=1.0), one heading style for the
        first chapter (margin_top=None), one heading style shared by chapters
        1-9 (margin_top=2.0). Anything more means per-chapter cloning has
        regressed.
        """
        chapters = [
            {"title": f"Ch{i}", "text": f"Ch{i}\n\nPara 1.\n\nPara 2.\n\nPara 3."}
            for i in range(10)
        ]
        path = self._generate(chapters)
        try:
            frags = load_kfx_fragments(path)
            style_count = sum(1 for f in frags if str(f.ftype) == "$157")
            assert style_count == 3, (
                f"Expected exactly 3 $157 styles for 10 uniform chapters "
                f"(1 body + 2 heading variants), got {style_count}. "
                "A larger count indicates per-chapter style cloning regression."
            )
        finally:
            os.unlink(path)

    def test_body_style_shared_when_font_size_uniform(self, load_kfx_fragments):
        """Chapters with the same font_size reference the same body style fid."""
        from kfxgen.kfxlib_minimal.ion import IS

        chapters = [
            {
                "title": f"Ch{i}",
                "text": f"Ch{i}\n\nBody paragraph one.\n\nBody paragraph two.",
            }
            for i in range(5)
        ]
        path = self._generate(chapters)
        try:
            frags = load_kfx_fragments(path)
            body_style_refs = []
            for f in frags:
                if str(f.ftype) != "$259":
                    continue
                v = f.value.value if hasattr(f.value, "value") else f.value
                outers = v.get(IS("$146")) or v.get(IS("$181")) or []
                children = list(iter_entries(outers))
                # First child is the chapter heading; remaining are body paragraphs
                for entry in children[1:]:
                    if hasattr(entry, "get"):
                        s = entry.get(IS("$157"))
                        if s is not None:
                            body_style_refs.append(str(s))
            # Skip chapters with no body refs (toc/copyright handled separately)
            chapter_only_refs = [r for r in body_style_refs if "link" not in r]
            unique_chapter_body = set(chapter_only_refs)
            assert len(unique_chapter_body) == 1, (
                f"Expected one shared body style for uniform chapters, got "
                f"{len(unique_chapter_body)}: {unique_chapter_body}"
            )

        finally:
            os.unlink(path)

    def test_distinct_styles_preserved_when_attributes_differ(self, load_kfx_fragments):
        """A chapter with font_size=0.75 must NOT share style with font_size=1.0 chapters."""
        chapters = [
            {
                "title": "Copyright",
                "text": "Copyright\n\nLegal notice.",
                "font_size": 0.75,
            },
            {"title": "Ch1", "text": "Ch1\n\nNormal text."},
            {"title": "Ch2", "text": "Ch2\n\nNormal text."},
        ]
        path = self._generate(chapters)
        try:
            frags = load_kfx_fragments(path)
            style_fids = {str(f.fid) for f in frags if str(f.ftype) == "$157"}
            # At minimum: body-1.0 + body-0.75 + heading-no-margin (first) + heading-margin (others)
            assert len(style_fids) >= 4, (
                f"Expected ≥4 distinct styles (body×2 + heading×2), got "
                f"{len(style_fids)}: {style_fids}"
            )
            # But not 6+ which would indicate per-chapter cloning
            assert len(style_fids) <= 8, (
                f"Expected ≤8 styles for 3 chapters with 2 font sizes, got "
                f"{len(style_fids)}: {style_fids}"
            )
        finally:
            os.unlink(path)


class TestPerChapterContentFragments:
    """Issue #2: each chapter must own its own $145 content fragment.

    Reference Calibre KFX emits one $145 per chapter (or finer); the prior
    singleton content_1 walked the entire book's text array on every nav
    lookup. Per-chapter split also unblocks #3 (nested $259 storyline).
    """

    def _generate(self, chapters):
        gen = NativeKFXGenerator()
        with tempfile.NamedTemporaryFile(suffix=".kfx", delete=False) as f:
            path = f.name
        gen.generate_full_book(
            title="Test Book",
            author="Test Author",
            chapters=chapters,
            output_path=path,
        )
        return path

    def test_one_145_per_chapter(self, load_kfx_fragments):
        chapters = [
            {"title": f"Ch{i}", "text": f"Ch{i}\n\nPara A.\n\nPara B."}
            for i in range(5)
        ]
        path = self._generate(chapters)
        try:
            frags = load_kfx_fragments(path)
            f145_count = sum(1 for f in frags if str(f.ftype) == "$145")
            assert f145_count == len(chapters), (
                f"Expected one $145 per chapter ({len(chapters)}), got "
                f"{f145_count}. Either singleton has regressed or splits "
                f"finer than per-chapter."
            )
            f145_fids = {str(f.fid) for f in frags if str(f.ftype) == "$145"}
            expected = {f"content_{i + 1}" for i in range(len(chapters))}
            assert f145_fids == expected, (
                f"Expected $145 fids {expected}, got {f145_fids}"
            )
        finally:
            os.unlink(path)

    def test_259_entries_reference_own_chapter_content(self, load_kfx_fragments):
        """Each $259 storyline's children reference the matching chapter's $145.

        Storyline `lN` contains entries that reference `content_{N+1}` (1-indexed
        per reference convention). $403 indices reset to 0 at chapter start.
        """
        from kfxgen.kfxlib_minimal.ion import IS

        chapters = [
            {"title": f"Ch{i}", "text": f"Ch{i}\n\nFirst.\n\nSecond."} for i in range(3)
        ]
        path = self._generate(chapters)
        try:
            frags = load_kfx_fragments(path)
            for f in frags:
                if str(f.ftype) != "$259":
                    continue
                sl_fid = str(f.fid)
                if not sl_fid.startswith("l"):
                    continue
                ch_idx = int(sl_fid[1:])
                expected = f"content_{ch_idx + 1}"
                v = f.value.value if hasattr(f.value, "value") else f.value
                outers = v.get(IS("$146")) or v.get(IS("$181")) or []
                for e in iter_entries(outers):
                    if not hasattr(e, "get"):
                        continue
                    cref = e.get(IS("$145"))
                    if cref is None:
                        continue  # image entry — skip
                    name = cref.get(IS("name")) if hasattr(cref, "get") else None
                    assert str(name) == expected, (
                        f"Storyline {sl_fid} child references {name!s}; "
                        f"expected {expected}"
                    )
        finally:
            os.unlink(path)


class TestInlineHyperlinks:
    """Issue #30: in-book hyperlinks (e.g. Contents page chapter title links)
    must be encoded as $142 character spans, not entry-level $179.

    Reference Calibre KFX uses $142 character-span markers; entry-level $179
    is non-tappable on Kindle so taps fall through to page-turn instead of
    jumping to the linked chapter. Fixed in v5.3.7.
    """

    def _generate_with_toc_links(self):
        """Build a book whose first chapter has toc_links to later chapters,
        triggering the in-book Contents-style hyperlink path."""
        gen = NativeKFXGenerator()
        with tempfile.NamedTemporaryFile(suffix=".kfx", delete=False) as f:
            path = f.name
        chapters = [
            {
                "title": "Contents",
                "text": "",
                "toc_links": [
                    {"text": "Chapter 1", "target_chapter_idx": 1},
                    {"text": "Chapter 2", "target_chapter_idx": 2},
                ],
            },
            {"title": "Chapter 1", "text": "Chapter 1\n\nFirst chapter body."},
            {"title": "Chapter 2", "text": "Chapter 2\n\nSecond chapter body."},
        ]
        gen.generate_full_book(
            title="Test",
            author="A",
            chapters=chapters,
            output_path=path,
        )
        return path

    def test_link_emitted_as_142_span_not_entry_level_179(self, load_kfx_fragments):
        from kfxgen.kfxlib_minimal.ion import IS

        path = self._generate_with_toc_links()
        try:
            frags = load_kfx_fragments(path)
            link_entries = []
            for f in frags:
                if str(f.ftype) != "$259":
                    continue
                v = f.value.value if hasattr(f.value, "value") else f.value
                outers = v.get(IS("$146")) or v.get(IS("$181")) or []
                for e in iter_entries(outers):
                    if not hasattr(e, "get"):
                        continue
                    if e.get(IS("$142")) is not None:
                        link_entries.append(e)

            assert link_entries, (
                "Expected at least one $259 entry with $142 character-span "
                "(in-book hyperlink). None found."
            )

            for e in link_entries:
                # Entry-level $179 must NOT be present — Kindle treats it as a
                # non-tappable structural reference and the link fails to fire.
                assert e.get(IS("$179")) is None, (
                    f"Link entry has both $142 and entry-level $179. "
                    f"Reference uses $142 only. Entry: {dict(e.items())}"
                )
                spans = e.get(IS("$142"))
                assert spans, "$142 present but empty"
                span = spans[0]
                # Required span fields per reference shape
                assert span.get(IS("$143")) is not None, (
                    "Span missing $143 (start offset)"
                )
                assert span.get(IS("$144")) is not None, "Span missing $144 (length)"
                assert span.get(IS("$179")) is not None, (
                    "Span missing $179 (anchor target)"
                )
                assert span.get(IS("$157")) is not None, (
                    "Span missing $157 (link style)"
                )
        finally:
            os.unlink(path)

    def test_anchors_carry_180_self_name(self, load_kfx_fragments):
        """Issue #51: $266 anchors must declare their own name in $180.

        Every $266 in a Calibre KFX Output build and in Amazon-produced KFX is
        shaped ($180, $183) or ($180, $186) — 100% carry $180, and none carry
        $143 inside $183. Without $180 the anchor has no name to resolve, so
        the $179 in a link span points at nothing and Kindle renders the run
        as plain text.
        """
        from kfxgen.kfxlib_minimal.ion import IS

        path = self._generate_with_toc_links()
        try:
            frags = load_kfx_fragments(path)
            anchors = [f for f in frags if str(f.ftype) == "$266"]
            assert anchors, "Expected $266 anchor fragments; none found"

            for f in anchors:
                v = f.value.value if hasattr(f.value, "value") else f.value
                name = v.get(IS("$180"))
                assert name is not None, (
                    f"Anchor {f.fid!s} missing $180 self-name. Value: {dict(v.items())}"
                )
                assert str(name) == str(f.fid), (
                    f"Anchor $180 is {name!s} but fragment id is {f.fid!s}; "
                    "reference KFX always matches the two."
                )
                position = v.get(IS("$183"))
                assert position is not None, f"Anchor {f.fid!s} missing $183"
                assert position.get(IS("$155")) is not None, (
                    f"Anchor {f.fid!s} $183 missing $155 (target eid)"
                )
                # No reference anchor carries $143 inside $183.
                assert position.get(IS("$143")) is None, (
                    f"Anchor {f.fid!s} has $143 inside $183; no reference KFX does."
                )
        finally:
            os.unlink(path)

    def test_every_link_span_resolves_to_an_anchor(self, load_kfx_fragments):
        """Issue #51: each $179 in a link span must name a real $266 anchor."""
        from kfxgen.kfxlib_minimal.ion import IS

        path = self._generate_with_toc_links()
        try:
            frags = load_kfx_fragments(path)
            anchor_names = set()
            for f in frags:
                if str(f.ftype) != "$266":
                    continue
                v = f.value.value if hasattr(f.value, "value") else f.value
                name = v.get(IS("$180"))
                if name is not None:
                    anchor_names.add(str(name))

            targets = []
            for f in frags:
                if str(f.ftype) != "$259":
                    continue
                v = f.value.value if hasattr(f.value, "value") else f.value
                for e in iter_entries(v.get(IS("$146")) or []):
                    if not hasattr(e, "get"):
                        continue
                    for span in e.get(IS("$142")) or []:
                        target = span.get(IS("$179"))
                        if target is not None:
                            targets.append(str(target))

            assert targets, "Expected at least one $179 link target"
            dangling = sorted(set(targets) - anchor_names)
            assert not dangling, (
                f"Link spans reference anchors that declare no $180: {dangling}"
            )
        finally:
            os.unlink(path)


class TestCoverInReadingFlow:
    """Issue #32: when a cover_image is provided, it must appear as a $259
    image entry at the start of the reading flow, but NOT in the TOC nav-pane.
    """

    def _generate_with_cover(self):
        gen = NativeKFXGenerator()
        with tempfile.NamedTemporaryFile(suffix=".kfx", delete=False) as f:
            path = f.name
        jpeg = MINIMAL_JPEG
        chapters = [
            {"title": "Chapter 1", "text": "Chapter 1\n\nFirst chapter body."},
            {"title": "Chapter 2", "text": "Chapter 2\n\nSecond chapter body."},
        ]
        gen.generate_full_book(
            title="Test",
            author="A",
            chapters=chapters,
            output_path=path,
            cover_image=jpeg,
        )
        return path

    def test_cover_referenced_from_259_when_provided(self, load_kfx_fragments):
        from kfxgen.kfxlib_minimal.ion import IS

        path = self._generate_with_cover()
        try:
            frags = load_kfx_fragments(path)
            cover_refs = 0
            for f in frags:
                if str(f.ftype) != "$259":
                    continue
                v = f.value.value if hasattr(f.value, "value") else f.value
                outers = v.get(IS("$146")) or v.get(IS("$181")) or []
                for e in iter_entries(outers):
                    if hasattr(e, "get") and str(e.get(IS("$175"))) == "cover_img":
                        cover_refs += 1
            assert cover_refs == 1, (
                f"Expected exactly 1 $259 entry referencing cover_img "
                f"(cover-in-reading-flow); got {cover_refs}."
            )
        finally:
            os.unlink(path)

    def test_cover_chapter_excluded_from_toc(self, load_kfx_fragments):
        """The cover chapter has no title and no TOC entry — only the real
        chapters appear in the nav-pane."""
        from kfxgen.kfxlib_minimal.ion import IS

        path = self._generate_with_cover()
        try:
            frags = load_kfx_fragments(path)

            def walk(o):
                if hasattr(o, "annotations") and hasattr(o, "value"):
                    yield from walk(o.value)
                    return
                if hasattr(o, "items"):
                    d = dict(o.items())
                    if str(d.get(IS("$235"), "")) == "$212":
                        for u in d.get(IS("$247"), []) or []:
                            inner = u.value if hasattr(u, "annotations") else u
                            if hasattr(inner, "items"):
                                di = dict(inner.items())
                                title_obj = di.get(IS("$241"), {})
                                title = ""
                                if hasattr(title_obj, "items"):
                                    title = str(
                                        dict(title_obj.items()).get(IS("$244"), "")
                                    )
                                yield title
                    for v in d.values():
                        yield from walk(v)
                elif isinstance(o, list):
                    for x in o:
                        yield from walk(x)

            for f in frags:
                if str(f.ftype) == "$389":
                    titles = list(
                        walk(f.value.value if hasattr(f.value, "value") else f.value)
                    )
                    assert len(titles) == 2, (
                        f"Expected 2 TOC entries (Chapter 1, Chapter 2); "
                        f"got {len(titles)}: {titles}. Cover chapter must be omitted."
                    )
                    assert titles == [
                        "Chapter 1",
                        "Chapter 2",
                    ], f"Expected TOC entries ['Chapter 1', 'Chapter 2']; got {titles}"
                    return
            raise AssertionError("No $389 TOC fragment found")
        finally:
            os.unlink(path)


class TestImageOnlyChapterHeadings:
    """Issue #33: chapters whose body is image-only (map pages, diagram pages)
    or whose title is structurally redundant (Title Page replaced with
    title+author body) must NOT emit the chapter title as a heading
    text chunk above the content."""

    def _generate(self, chapters, cover=None):
        gen = NativeKFXGenerator()
        with tempfile.NamedTemporaryFile(suffix=".kfx", delete=False) as f:
            path = f.name
        kwargs = {
            "title": "Test",
            "author": "A",
            "chapters": chapters,
            "output_path": path,
        }
        if cover is not None:
            kwargs["cover_image"] = cover
        kwargs["images"] = {"images/x.jpg": MINIMAL_JPEG}
        gen.generate_full_book(**kwargs)
        return path

    def _first_chunk_kind(self, path, load_kfx_fragments, target_pos):
        from kfxgen.kfxlib_minimal.ion import IS

        frags = load_kfx_fragments(path)
        for f in frags:
            if str(f.ftype) != "$259":
                continue
            v = f.value.value if hasattr(f.value, "value") else f.value
            outers = v.get(IS("$146")) or v.get(IS("$181")) or []
            for e in iter_entries(outers):
                if not hasattr(e, "get"):
                    continue
                p = e.get(IS("$155"))
                if p is not None and int(p) == target_pos:
                    if e.get(IS("$175")) is not None:
                        return "image"
                    if e.get(IS("$145")) is not None:
                        return "text"
                    return "unknown"
        return None

    def _toc_pos(self, path, load_kfx_fragments, want_title):
        from kfxgen.kfxlib_minimal.ion import IS

        frags = load_kfx_fragments(path)

        def walk(o):
            if hasattr(o, "annotations") and hasattr(o, "value"):
                yield from walk(o.value)
                return
            if hasattr(o, "items"):
                d = dict(o.items())
                if str(d.get(IS("$235"), "")) == "$212":
                    for u in d.get(IS("$247"), []) or []:
                        inner = u.value if hasattr(u, "annotations") else u
                        if hasattr(inner, "items"):
                            di = dict(inner.items())
                            title_obj = di.get(IS("$241"), {})
                            title = ""
                            if hasattr(title_obj, "items"):
                                title = str(dict(title_obj.items()).get(IS("$244"), ""))
                            pos_obj = di.get(IS("$246"), {})
                            pos = None
                            if hasattr(pos_obj, "items"):
                                pos = dict(pos_obj.items()).get(IS("$155"))
                            yield (title, int(pos) if pos else None)
                for v in d.values():
                    yield from walk(v)
            elif isinstance(o, list):
                for x in o:
                    yield from walk(x)

        for f in frags:
            if str(f.ftype) == "$389":
                for t, p in walk(
                    f.value.value if hasattr(f.value, "value") else f.value
                ):
                    if t == want_title:
                        return p
        return None

    def test_image_only_chapter_skips_heading(self, load_kfx_fragments):
        """A chapter whose body is just an IMG token has its first $259
        entry pointing at the image, not at a text heading chunk."""
        chapters = [
            {"title": "Maps", "text": "\x00IMG\x01images/x.jpg\x01\x00"},
            {"title": "Chapter 1", "text": "Chapter 1\n\nFirst body paragraph."},
        ]
        path = self._generate(chapters)
        try:
            pos = self._toc_pos(path, load_kfx_fragments, "Maps")
            assert pos is not None, "TOC missing 'Maps' entry"
            kind = self._first_chunk_kind(path, load_kfx_fragments, pos)
            assert kind == "image", (
                f"Expected Maps chapter's TOC target to be an image entry "
                f"(no heading); got kind={kind}."
            )
            # Real chapter still has heading
            pos2 = self._toc_pos(path, load_kfx_fragments, "Chapter 1")
            kind2 = self._first_chunk_kind(path, load_kfx_fragments, pos2)
            assert kind2 == "text", (
                f"Expected Chapter 1 to keep its heading text; got kind={kind2}."
            )
        finally:
            os.unlink(path)

    def test_omit_title_heading_flag_suppresses_heading(self, load_kfx_fragments):
        """The `_omit_title_heading` flag (set by converter for Title Page
        after replacement) skips the chapter-title heading even when the
        body has text."""
        chapters = [
            {
                "title": "Title Page",
                "text": "Test\n\nby\n\nA",
                "_omit_title_heading": True,
            },
            {"title": "Chapter 1", "text": "Chapter 1\n\nBody."},
        ]
        path = self._generate(chapters)
        try:
            # Implicit assertion: raises if "Title Page" isn't in the TOC.
            self._toc_pos(path, load_kfx_fragments, "Title Page")
            # The first chunk should be the replaced body text, NOT the
            # title heading. Both are text chunks, so we verify by
            # checking the $403 index — heading would have been chunk 0
            # of content_1; replaced-body first paragraph lands at chunk 0
            # too, so this test relies on the heading being absent rather
            # than indexed differently. Easier check: count chunks.
            from kfxgen.kfxlib_minimal.ion import IS

            frags = load_kfx_fragments(path)
            for f in frags:
                if str(f.ftype) == "$259" and str(f.fid) == "l0":
                    v = f.value.value if hasattr(f.value, "value") else f.value
                    outers = v.get(IS("$146")) or []
                    if outers and hasattr(outers[0], "get"):
                        children = list(iter_entries(outers))
                        # Without omit: heading + 3 body paragraphs = 4 chunks
                        # With omit:    3 body paragraphs = 3 chunks
                        assert len(children) == 3, (
                            f"Expected 3 chunks (no heading); got {len(children)}"
                        )
                    break
        finally:
            os.unlink(path)


class TestThumbnailFix:
    """Issue #39: Kindle home-screen thumbnail extraction.

    Verified on Paperwhite that two changes are required for thumbnails
    to appear when the file is side-loaded via USB:
    - Cover $164 must include $162 MIME type ('image/jpg' for JPEG covers)
    - ASIN must be 32-char alphanumeric (not the prior `ASIN_<10>` format)

    The Voyage extracts no thumbnail from any sideloaded file — AZW3,
    MOBI or KFX alike — while a store-bought book shows its cover from
    artwork Amazon delivers. So the limitation is the device's, not a
    missing field in our output. Controlled on hardware; it had been an
    untested inference from two negatives on our own files.
    """

    def _generate_with_cover(self):
        gen = NativeKFXGenerator()
        with tempfile.NamedTemporaryFile(suffix=".kfx", delete=False) as f:
            path = f.name
        jpeg = MINIMAL_JPEG
        chapters = [
            {"title": "Chapter 1", "text": "Chapter 1\n\nFirst body."},
            {"title": "Chapter 2", "text": "Chapter 2\n\nSecond body."},
        ]
        gen.generate_full_book(
            title="Test",
            author="A",
            chapters=chapters,
            output_path=path,
            cover_image=jpeg,
        )
        return path

    def test_cover_164_has_mime_type(self, load_kfx_fragments):
        """Cover $164 must have $162 = 'image/jpg' (or 'image/png')."""
        from kfxgen.kfxlib_minimal.ion import IS

        path = self._generate_with_cover()
        try:
            frags = load_kfx_fragments(path)
            cover = next(
                (
                    f
                    for f in frags
                    if str(f.ftype) == "$164" and str(f.fid) == "cover_img"
                ),
                None,
            )
            assert cover is not None, "Cover $164 not found"
            v = cover.value.value if hasattr(cover.value, "value") else cover.value
            mime = v.get(IS("$162"))
            assert mime is not None, (
                "Cover $164 missing $162 MIME — Kindle home-screen "
                "thumbnail extraction needs this (#39)"
            )
            assert str(mime) == "image/jpg", (
                f"Expected $162 = 'image/jpg' for JPEG cover; got {mime!r}"
            )
        finally:
            os.unlink(path)

    def test_asin_is_32_chars_no_prefix(self, load_kfx_fragments):
        """ASIN must be 32-char alphanumeric (no `ASIN_` prefix) to enable
        Kindle home-screen thumbnail extraction (#39)."""
        from kfxgen.kfxlib_minimal.ion import IS

        path = self._generate_with_cover()
        try:
            frags = load_kfx_fragments(path)
            for f in frags:
                if str(f.ftype) != "$490":
                    continue
                v = f.value.value if hasattr(f.value, "value") else f.value
                for entry in v.get(IS("$491")) or []:
                    if not hasattr(entry, "get"):
                        continue
                    if str(entry.get(IS("$495"))) != "kindle_title_metadata":
                        continue
                    for kv in entry.get(IS("$258"), []) or []:
                        if hasattr(kv, "get") and str(kv.get(IS("$492"))) == "ASIN":
                            asin = str(kv.get(IS("$307")))
                            assert len(asin) == 32, (
                                f"ASIN must be 32 chars; got {asin!r} (len={len(asin)})"
                            )
                            assert not asin.startswith("ASIN_"), (
                                f"ASIN must not have 'ASIN_' prefix; got {asin!r}"
                            )
                            return
                break
            raise AssertionError("ASIN not found in $490 metadata")
        finally:
            os.unlink(path)


class TestHalfTitlePageEndToEnd:
    """#107: end-to-end guard at the chunk-emission layer. Drives the
    real converter -> generator pipeline and asserts the structural
    label 'Half Title Page' never reaches an emitted chunk (the exact
    user-reported symptom: the words appeared on the page)."""

    def test_half_title_label_not_emitted_as_chunk(self):
        from kfxgen.converter import _replace_title_page

        log = MagicMock()
        log.info = log.warn = log.error = log.debug = lambda *a, **k: None

        # Shape the converter produces for a half-title front-matter entry.
        chapters = [
            {"title": "Half Title Page", "text": "The Real Title\n"},
            {"title": "Chapter 1", "text": "Chapter 1\n\nBody of chapter one."},
        ]
        _replace_title_page(
            chapters, {"title": "The Real Title", "author": "Jane Author"}, log
        )

        result = NativeKFXGenerator()._build_chapter_content(chapters)
        chunk_texts = [c["text"] for c in result["all_chunks"]]

        # The structural label must never be an emitted chunk.
        assert "Half Title Page" not in chunk_texts, (
            f"half-title label leaked into chunks: {chunk_texts}"
        )
        # The book title still appears (as body text, not a heading).
        assert "The Real Title" in chunk_texts
        # Real chapters are unaffected.
        assert "Chapter 1" in chunk_texts


@pytest.mark.unit
def test_emphasis_spans_emit_142():
    from kfxgen.kfxlib_minimal.ion import IS

    gen = NativeKFXGenerator()
    frag = gen.build_fragment_259(
        ["s0"],
        content_refs=[("content_1", 0)],
        entity_name="l0",
        positions=[1001],
        outer_position=1000,
        outer_style="s0",
        chunk_kinds=["text"],
        emphasis_spans=[[(2, 3, "s0it")]],
    )
    child = frag.value[IS("$146")][0]
    spans = child[IS("$142")]
    assert spans[0][IS("$143")] == 2
    assert spans[0][IS("$144")] == 3
    assert spans[0][IS("$157")] == IS("s0it")
    assert IS("$179") not in spans[0]


@pytest.mark.unit
def test_emphasis_block_produces_italic_span_in_book(tmp_path):
    from kfxgen.kfxlib_minimal.ion import IS
    from kfxgen.inline_style import FLAG_ITALIC

    gen = NativeKFXGenerator()
    chapters = [
        {
            "title": "Ch",
            "text": "a big cat",
            "blocks": [
                {"text": "a big cat", "spans": [(2, 3, frozenset({FLAG_ITALIC}))]}
            ],
        }
    ]
    out = tmp_path / "out.kfx"
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(out)
    )
    # An italic $157 ($12 -> $382) must exist among emitted fragments.
    styles = [f for f in gen.fragments if str(f.ftype) == "$157"]
    assert any(
        IS("$12") in f.value and f.value[IS("$12")] == IS("$382") for f in styles
    )


@pytest.mark.unit
def test_plain_chapter_emits_no_emphasis_fragments(tmp_path):
    from kfxgen.kfxlib_minimal.ion import IS

    gen = NativeKFXGenerator()
    chapters = [{"title": "Ch", "text": "plain text only"}]  # no blocks
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    styles = [f for f in gen.fragments if str(f.ftype) == "$157"]
    assert all(IS("$12") not in f.value for f in styles)  # no italic anywhere


@pytest.mark.unit
def test_block_style_produces_aligned_indented_157(tmp_path):
    from kfxgen.kfxlib_minimal.ion import IS

    gen = NativeKFXGenerator()
    chapters = [
        {
            "title": "Ch",
            "text": "centered indented line",
            "blocks": [
                {
                    "text": "centered indented line",
                    "spans": [],
                    "block_style": {"align": "center", "indent": ("2", "$308")},
                }
            ],
        }
    ]
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    styles = [f for f in gen.fragments if str(f.ftype) == "$157"]
    # A style must exist with text-align center, text-indent 2em, no padding-top.
    hit = [
        f
        for f in styles
        if f.value.get(IS("$34")) == IS("$320")
        and IS("$36") in f.value
        and f.value[IS("$36")].get(IS("$306")) == IS("$308")
        and IS("$47") not in f.value
    ]
    assert hit, "expected a centered+indented $157 with padding-top suppressed"


@pytest.mark.unit
def test_no_block_style_emits_default_align_and_indent(tmp_path):
    from kfxgen.kfxlib_minimal.ion import IS

    gen = NativeKFXGenerator()
    chapters = [{"title": "Ch", "text": "plain body text"}]  # no blocks/block_style
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    styles = [f for f in gen.fragments if str(f.ftype) == "$157"]
    # Every body style keeps justify ($321) and indent 0; none carry a non-% indent unit.
    for f in styles:
        if IS("$34") in f.value:
            assert f.value[IS("$34")] in (
                IS("$321"),
                IS("$320"),
            )  # justify or heading-center if any
        if IS("$36") in f.value:
            assert f.value[IS("$36")][IS("$306")] == IS(
                "$314"
            )  # default % unit, value 0


@pytest.mark.unit
def test_per_chapter_font_size_not_leaked_from_last_chapter(tmp_path):
    """Regression: plain-text block-style path must use each chapter's own
    font_size, not the leaked final chapter's value from an earlier loop."""
    from kfxgen.kfxlib_minimal.ion import IS, IonDecimal

    gen = NativeKFXGenerator()
    chapters = [
        {"title": "Copyright", "text": "c 2026 Author", "font_size": 0.75},
        {"title": "Chapter One", "text": "The main body text begins here."},
    ]
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    styles = [f for f in gen.fragments if str(f.ftype) == "$157"]
    # The first chapter has font_size=0.75 (non-default), so at least one $157
    # must carry $16 with $307=0.75 and $306=$505 (rem unit).
    small_styles = [
        f
        for f in styles
        if IS("$16") in f.value
        and f.value[IS("$16")].get(IS("$307")) == IonDecimal("0.75")
        and f.value[IS("$16")].get(IS("$306")) == IS("$505")
    ]
    assert small_styles, (
        "expected a $157 with font_size=0.75rem for the first chapter; "
        "got none — leaked-loop-variable bug may still be present"
    )


@pytest.mark.unit
def test_block_margin_left_produces_overridden_48(tmp_path):
    from kfxgen.kfxlib_minimal.ion import IS, IonDecimal

    gen = NativeKFXGenerator()
    chapters = [
        {
            "title": "Ch",
            "text": "quoted line",
            "blocks": [
                {
                    "text": "quoted line",
                    "spans": [],
                    "block_style": {
                        "align": None,
                        "indent": None,
                        "margin_left": ("2", "$308"),
                        "margin_right": None,
                    },
                }
            ],
        }
    ]
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    styles = [f for f in gen.fragments if str(f.ftype) == "$157"]
    hit = [
        f
        for f in styles
        if IS("$48") in f.value
        and f.value[IS("$48")].get(IS("$307")) == IonDecimal("2")
        and f.value[IS("$48")].get(IS("$306")) == IS("$308")
    ]
    assert hit, "expected a $157 with margin-left overridden to 2em"


@pytest.mark.unit
def test_block_margin_right_produces_50(tmp_path):
    from kfxgen.kfxlib_minimal.ion import IS, IonDecimal

    gen = NativeKFXGenerator()
    chapters = [
        {
            "title": "Ch",
            "text": "quoted line",
            "blocks": [
                {
                    "text": "quoted line",
                    "spans": [],
                    "block_style": {
                        "align": None,
                        "indent": None,
                        "margin_left": None,
                        "margin_right": ("3", "$308"),
                    },
                }
            ],
        }
    ]
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    styles = [f for f in gen.fragments if str(f.ftype) == "$157"]
    hit = [
        f
        for f in styles
        if IS("$50") in f.value
        and f.value[IS("$50")].get(IS("$307")) == IonDecimal("3")
        and f.value[IS("$50")].get(IS("$306")) == IS("$308")
    ]
    assert hit, "expected a $157 with margin-right ($50) emitted as 3em"


@pytest.mark.unit
def test_no_block_style_keeps_default_margins(tmp_path):
    from kfxgen.kfxlib_minimal.ion import IS

    gen = NativeKFXGenerator()
    chapters = [{"title": "Ch", "text": "plain body text"}]  # no blocks
    gen.generate_full_book(
        title="T",
        author="A",
        chapters=chapters,
        output_path=str(tmp_path / "o.kfx"),
    )
    styles = [f for f in gen.fragments if str(f.ftype) == "$157"]
    for f in styles:
        if IS("$48") in f.value:
            assert f.value[IS("$48")][IS("$306")] == IS("$314")  # default % unit
        assert IS("$50") not in f.value  # margin-right never default


def test_build_fragment_418_is_raw_blob():
    g = NativeKFXGenerator()  # __init__ sets self.symtab
    frag = g.build_fragment_418("resource/font0", b"\x00\x01\x00\x00data")
    assert frag.ftype == IS("$418")
    assert frag.fid == IS("resource/font0")
    assert isinstance(frag.value, IonBLOB)
    assert bytes(frag.value) == b"\x00\x01\x00\x00data"


def test_build_fragment_262_regular_omits_descriptors():
    g = NativeKFXGenerator()
    frag = g.build_fragment_262("foo-400", "resource/font0", weight=400, italic=False)
    assert frag.ftype == IS("$262")
    # $262 is a self-keyed root fragment in final KFX: fid == "$262", NOT the
    # family name (kfxlib rejects family-named $262 outside KPF prepub).
    assert frag.fid == IS("$262")
    v = frag.value
    assert v[IS("$11")] == "foo-400"
    assert v[IS("$165")] == "resource/font0"
    assert IS("$13") not in v  # normal weight omitted
    assert IS("$12") not in v  # upright omitted


def test_build_fragment_262_bold_italic_sets_descriptors():
    g = NativeKFXGenerator()
    frag = g.build_fragment_262("foo-700i", "resource/font1", weight=700, italic=True)
    v = frag.value
    assert v[IS("$13")] == IS("$361")  # bold
    assert v[IS("$12")] == IS("$382")  # italic


def test_generate_full_book_emits_font_fragments():
    from kfxgen.font_table import FontTable, Face

    g = NativeKFXGenerator()
    face = Face(
        css_family="foo",
        weight=700,
        italic=False,
        data=b"\x00\x01\x00\x00fontbytes",
        emitted_family="foo-700",
        location="resource/font0",
    )
    g.generate_full_book(
        title="T",
        author="A",
        chapters=[{"title": "C1", "text": "Hello world."}],
        font_table=FontTable([face]),
    )
    types = [str(f.ftype) for f in g.fragments]
    assert "$418" in types
    assert "$262" in types


def test_generate_full_book_no_font_table_emits_no_font_fragments():
    g = NativeKFXGenerator()
    g.generate_full_book(
        title="T", author="A", chapters=[{"title": "C1", "text": "Hi."}]
    )
    types = [str(f.ftype) for f in g.fragments]
    assert "$418" not in types and "$262" not in types


def test_build_fragment_157_sets_font_family():
    g = NativeKFXGenerator()
    g.next_entity_id = 1
    frag = g.build_fragment_157(entity_name="s0", font_family="foo-400")
    assert frag.value[IS("$11")] == "foo-400"


def test_build_fragment_157_without_font_family_omits_11():
    g = NativeKFXGenerator()
    g.next_entity_id = 1
    frag = g.build_fragment_157(entity_name="s0")
    assert IS("$11") not in frag.value


def test_font_applied_to_body_and_emphasis_runs():
    # Mirrors the real chapter shape: a "blocks" list of {text, spans,
    # block_style}. One paragraph in family "foo" with a bold span. The body
    # run resolves to the regular face; the bold span resolves to the real
    # bold face (no synthetic $13 needed).
    from kfxgen.font_table import Face, FontTable
    from kfxgen.inline_style import FLAG_BOLD

    g = NativeKFXGenerator()
    face_r = Face("foo", 400, False, b"\x00\x01\x00\x00r", "foo-400", "resource/font0")
    face_b = Face("foo", 700, False, b"\x00\x01\x00\x00b", "foo-700", "resource/font1")
    chapter = {
        "title": "C1",
        "text": "Normal bold.",
        "blocks": [
            {
                "text": "Normal bold.",
                "spans": [(7, 4, frozenset({FLAG_BOLD}))],
                "block_style": {"font_family": ["foo"]},
            }
        ],
    }
    g.generate_full_book(
        title="T",
        author="A",
        chapters=[chapter],
        font_table=FontTable([face_r, face_b]),
    )
    styles = [f for f in g.fragments if str(f.ftype) == "$157"]
    fams = {f.value[IS("$11")] for f in styles if IS("$11") in f.value}
    assert "foo-400" in fams  # body run in the regular face
    assert "foo-700" in fams  # bold run in the real bold face


def _override_kindle_font(frag):
    """Pull the override_kindle_font value out of a $490 book-metadata frag."""
    for elem in frag.value[IS("$491")]:
        if IS("$495") in elem and elem[IS("$495")] == "kindle_title_metadata":
            for e in elem[IS("$258")]:
                if IS("$492") in e and e[IS("$492")] == "override_kindle_font":
                    return e[IS("$307")]
    return None


def test_override_kindle_font_true_when_fonts_embedded():
    from kfxgen.font_table import Face, FontTable

    g = NativeKFXGenerator()
    g.font_table = FontTable(
        [Face("foo", 400, False, b"\x00\x01\x00\x00", "foo-400", "resource/font0")]
    )
    frag = g.build_fragment_490("T", "A", "asin", "cid")
    # Embedded fonts must win over the device's selected font.
    assert _override_kindle_font(frag) is True


def test_override_kindle_font_false_without_fonts():
    g = NativeKFXGenerator()  # empty font_table -> respect device font
    frag = g.build_fragment_490("T", "A", "asin", "cid")
    assert _override_kindle_font(frag) is False


def test_fonts_registered_in_entity_map_and_index(tmp_path):
    # kfxlib rejects font fragments that aren't registered in the container's
    # entity map / $419 entity index ("missing from entity map"), which stops
    # the Kindle from resolving them. The map is the one the container writes
    # from the fragments it holds (#282), read back from the file.
    from kfxgen.font_table import Face, FontTable

    g = NativeKFXGenerator()
    face = Face("foo", 400, False, b"\x00\x01\x00\x00x", "foo-400", "resource/font0")
    out = tmp_path / "fonts.kfx"
    g.generate_full_book(
        title="T",
        author="A",
        chapters=[{"title": "C1", "text": "Hi."}],
        font_table=FontTable([face]),
        output_path=str(out),
    )
    (container,) = by_type(load_fragments(out), "$270")
    ftypes = {int(kind) for kind, _id in val(container)["$181"]}
    assert 262 in ftypes  # @font-face decl registered
    assert 418 in ftypes  # raw font bytes registered

    frag419 = next(f for f in g.fragments if str(f.ftype) == "$419")
    names = {str(s) for s in frag419.value[IS("$252")][0][IS("$181")]}
    # $418 raw-font location is registered; $262 is self-keyed so not listed
    # here by family name.
    assert "resource/font0" in names  # $418 fid
    assert "foo-400" not in names


def test_per_chunk_body_styles_registered_in_entity_map():
    # Paragraphs with differing block styles allocate distinct $157 fragments;
    # every one must be registered or kfxlib reports "missing from entity map".
    g = NativeKFXGenerator()
    chapters = [
        {
            "title": "C1",
            "text": "left para right para",
            "blocks": [
                {"text": "left para", "spans": [], "block_style": {"align": "left"}},
                {"text": "right para", "spans": [], "block_style": {"align": "right"}},
            ],
        }
    ]
    g.generate_full_book(title="T", author="A", chapters=chapters)
    style_fids = {str(f.fid) for f in g.fragments if str(f.ftype) == "$157"}
    frag419 = next(f for f in g.fragments if str(f.ftype) == "$419")
    registered = {str(s) for s in frag419.value[IS("$252")][0][IS("$181")]}
    missing = style_fids - registered
    assert not missing, f"$157 styles missing from $419 entity index: {missing}"


def test_block_level_bold_selects_bold_face():
    # A paragraph made bold via CSS (block_style bold=True), no inline tags,
    # must resolve to the embedded bold face (#15 follow-up: #34).
    from kfxgen.font_table import Face, FontTable

    g = NativeKFXGenerator()
    face_r = Face("foo", 400, False, b"\x00\x01\x00\x00r", "foo-400", "resource/font0")
    face_b = Face("foo", 700, False, b"\x00\x01\x00\x00b", "foo-700", "resource/font1")
    chapter = {
        "title": "C1",
        "text": "Bold para.",
        "blocks": [
            {
                "text": "Bold para.",
                "spans": [],
                "block_style": {
                    "font_family": ["foo"],
                    "bold": True,
                    "italic": False,
                },
            }
        ],
    }
    g.generate_full_book(
        title="T",
        author="A",
        chapters=[chapter],
        font_table=FontTable([face_r, face_b]),
    )
    styles = [f for f in g.fragments if str(f.ftype) == "$157"]
    fams = {f.value[IS("$11")] for f in styles if IS("$11") in f.value}
    assert "foo-700" in fams  # block-level bold -> real bold face


def test_block_level_bold_without_fonts_is_written():
    # No embedded fonts: block bold is still written as $13: $361, as Kindle
    # Previewer 4 writes it (#367). #34 had left it out to keep no-font
    # books byte-identical.
    g = NativeKFXGenerator()
    chapter = {
        "title": "C1",
        "text": "Bold para.",
        "blocks": [{"text": "Bold para.", "spans": [], "block_style": {"bold": True}}],
    }
    g.generate_full_book(title="T", author="A", chapters=[chapter])
    body = [
        f
        for f in g.fragments
        if str(f.ftype) == "$157" and not str(f.fid).endswith(("_em", "_h", "_link"))
    ]
    assert body, "expected a body style"
    assert any(f.value.get(IS("$13")) == IS("$361") for f in body)


# ── #52: superscript / subscript character styles ────────────────────────────


@pytest.mark.unit
def test_build_157_emits_44_baseline_style():
    from kfxgen.kfxlib_minimal.ion import IS

    gen = NativeKFXGenerator()
    frag = gen.build_fragment_157(entity_name="sup0", baseline_style="$370")
    assert IS("$44") in frag.value, "baseline_style did not emit $44"
    assert frag.value[IS("$44")] == IS("$370"), "super must emit $370"
    assert IS("$31") not in frag.value, "numeric shift retired by #123"

    sub = gen.build_fragment_157(entity_name="sub0", baseline_style="$371")
    assert sub.value[IS("$44")] == IS("$371"), "sub must emit $371"


@pytest.mark.unit
def test_build_157_omits_baseline_style_by_default():
    from kfxgen.kfxlib_minimal.ion import IS

    gen = NativeKFXGenerator()
    frag = gen.build_fragment_157(entity_name="plain0")
    assert IS("$44") not in frag.value
    assert IS("$31") not in frag.value


@pytest.mark.unit
def test_superscript_span_produces_raised_small_style(tmp_path):
    """Reference noteref styles are a reduced font-size plus $44 baseline
    style. A FLAG_SUPER run must produce $370. (#52, #123)"""
    from kfxgen.kfxlib_minimal.ion import IS
    from kfxgen.inline_style import FLAG_SUPER

    gen = NativeKFXGenerator()
    chapters = [
        {
            "title": "Ch",
            "text": "note1",
            "blocks": [{"text": "note1", "spans": [(4, 1, frozenset({FLAG_SUPER}))]}],
        }
    ]
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    styles = [f for f in gen.fragments if str(f.ftype) == "$157"]
    raised = [f for f in styles if IS("$44") in f.value]
    assert raised, "No $157 carries $44 (baseline style) for a superscript run"
    for f in raised:
        assert f.value[IS("$44")] == IS("$370"), "Superscript must emit $370 (raised)"
        assert IS("$16") in f.value, "Superscript style must reduce font-size ($16)"
        assert float(str(f.value[IS("$16")][IS("$307")])) < 1.0


@pytest.mark.unit
def test_subscript_span_produces_lowered_style(tmp_path):
    from kfxgen.kfxlib_minimal.ion import IS
    from kfxgen.inline_style import FLAG_SUB

    gen = NativeKFXGenerator()
    chapters = [
        {
            "title": "Ch",
            "text": "H2O",
            "blocks": [{"text": "H2O", "spans": [(1, 1, frozenset({FLAG_SUB}))]}],
        }
    ]
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    styles = [f for f in gen.fragments if str(f.ftype) == "$157"]
    lowered = [f for f in styles if IS("$44") in f.value]
    assert lowered, "No $157 carries $44 for a subscript run"
    for f in lowered:
        assert f.value[IS("$44")] == IS("$371"), "Subscript must emit $371 (lowered)"


@pytest.mark.unit
def test_superscript_composes_with_italic(tmp_path):
    from kfxgen.kfxlib_minimal.ion import IS
    from kfxgen.inline_style import FLAG_ITALIC, FLAG_SUPER

    gen = NativeKFXGenerator()
    chapters = [
        {
            "title": "Ch",
            "text": "a2",
            "blocks": [
                {"text": "a2", "spans": [(1, 1, frozenset({FLAG_ITALIC, FLAG_SUPER}))]}
            ],
        }
    ]
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    styles = [f for f in gen.fragments if str(f.ftype) == "$157"]
    assert any(
        IS("$44") in f.value
        and IS("$12") in f.value
        and f.value[IS("$12")] == IS("$382")
        for f in styles
    ), "Expected one $157 carrying both italic ($12) and baseline style ($44)"


# ── #53: in-body links resolve to $266 anchors ───────────────────────────────


def _link_book_chapters():
    """Chapter 1 carries a noteref pointing into the endnotes chapter, which
    carries the matching anchor — the real footnote shape."""
    from kfxgen.inline_style import FLAG_SUPER, make_link_flag

    marker_flags = frozenset({FLAG_SUPER, make_link_flag("endnotes.xhtml#note1")})
    return [
        {
            "title": "Chapter One",
            "text": "Body text1",
            "blocks": [
                {
                    "text": "Body text1",
                    "spans": [(9, 1, marker_flags)],
                    "anchor_keys": ["chapter_001.xhtml#ref1"],
                }
            ],
        },
        {
            "title": "Endnotes",
            "text": "1 The note itself.",
            "blocks": [
                {
                    "text": "1 The note itself.",
                    "spans": [],
                    "anchor_keys": ["endnotes.xhtml#note1"],
                }
            ],
        },
    ]


def _anchor_index(gen):
    from kfxgen.kfxlib_minimal.ion import IS

    out = {}
    for f in gen.fragments:
        if str(f.ftype) != "$266":
            continue
        v = f.value.value if hasattr(f.value, "value") else f.value
        out[str(v[IS("$180")])] = v[IS("$183")][IS("$155")]
    return out


def _link_spans(gen):
    from kfxgen.kfxlib_minimal.ion import IS

    found = []
    for f in gen.fragments:
        if str(f.ftype) != "$259":
            continue
        v = f.value.value if hasattr(f.value, "value") else f.value
        for e in iter_entries(v.get(IS("$146")) or []):
            for span in e.get(IS("$142")) or []:
                if IS("$179") in span:
                    found.append((e, span))
    return found


@pytest.mark.unit
def test_body_link_emits_anchor_and_resolving_span(tmp_path):
    gen = NativeKFXGenerator()
    gen.generate_full_book(
        title="T",
        author="A",
        chapters=_link_book_chapters(),
        output_path=str(tmp_path / "o.kfx"),
    )
    anchors = _anchor_index(gen)
    spans = _link_spans(gen)
    assert spans, "Noteref produced no $179 link span"
    from kfxgen.kfxlib_minimal.ion import IS

    for _entry, span in spans:
        assert str(span[IS("$179")]) in anchors, (
            f"Link span targets {span[IS('$179')]!s}, which is not a declared anchor"
        )


@pytest.mark.unit
def test_body_link_anchor_points_at_the_target_chapter(tmp_path):
    """The anchor for endnotes.xhtml#note1 must land on a position inside the
    endnotes chapter, not the chapter the marker lives in."""
    from kfxgen.kfxlib_minimal.ion import IS

    gen = NativeKFXGenerator()
    gen.generate_full_book(
        title="T",
        author="A",
        chapters=_link_book_chapters(),
        output_path=str(tmp_path / "o.kfx"),
    )
    anchors = _anchor_index(gen)
    spans = _link_spans(gen)
    target_pos = anchors[str(spans[0][1][IS("$179")])]

    # Collect the eids belonging to each $259 storyline.
    per_story = {}
    for f in gen.fragments:
        if str(f.ftype) != "$259":
            continue
        v = f.value.value if hasattr(f.value, "value") else f.value
        per_story[str(f.fid)] = [
            e[IS("$155")] for e in iter_entries(v.get(IS("$146")) or [])
        ]

    owning = [name for name, eids in per_story.items() if target_pos in eids]
    assert owning == ["l1"], (
        f"Anchor position {target_pos} belongs to {owning}; expected the "
        f"endnotes storyline l1"
    )


@pytest.mark.unit
def test_unresolvable_link_target_emits_no_dangling_reference(tmp_path):
    from kfxgen.inline_style import make_link_flag

    gen = NativeKFXGenerator()
    chapters = [
        {
            "title": "Ch",
            "text": "a b",
            "blocks": [
                {
                    "text": "a b",
                    "spans": [(2, 1, frozenset({make_link_flag("missing.xhtml#x")}))],
                    "anchor_keys": [],
                }
            ],
        }
    ]
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    assert not _link_spans(gen), "Emitted a $179 for a target with no anchor"


@pytest.mark.unit
def test_unreferenced_anchor_ids_emit_no_anchor_fragments(tmp_path):
    """Every id in the source would be thousands of $266 fragments. Only ids
    something actually links to are worth emitting."""
    gen = NativeKFXGenerator()
    chapters = [
        {
            "title": "Ch",
            "text": "text",
            "blocks": [
                {"text": "text", "spans": [], "anchor_keys": ["c.xhtml#unused"]}
            ],
        }
    ]
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    assert _anchor_index(gen) == {}


# ── #62: anchors on elided/image blocks must survive ─────────────────────────


@pytest.mark.unit
def test_anchor_on_title_duplicate_block_survives_elision(tmp_path):
    """A back-matter file often opens with a heading equal to the chapter title.
    That block is elided as redundant — but it carries the id the TOC links to,
    so dropping its anchor_keys silently killed the link. (#62)"""
    from kfxgen.inline_style import make_link_flag

    gen = NativeKFXGenerator()
    chapters = [
        {
            "title": "Contents",
            "text": "Notes",
            "blocks": [
                {
                    "text": "Notes",
                    "spans": [
                        (0, 5, frozenset({make_link_flag("notes.xhtml#toc_55")}))
                    ],
                    "anchor_keys": [],
                }
            ],
        },
        {
            "title": "Notes",
            "text": "NOTES\n\nFirst note.",
            "blocks": [
                {"text": "NOTES", "spans": [], "anchor_keys": ["notes.xhtml#toc_55"]},
                {"text": "First note.", "spans": [], "anchor_keys": []},
            ],
        },
    ]
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    anchors = {
        str((f.value.value if hasattr(f.value, "value") else f.value)[IS_180()])
        for f in gen.fragments
        if str(f.ftype) == "$266"
    }
    targets = _collect_link_targets(gen)
    assert targets, "link to an elided-heading anchor was dropped entirely"
    assert set(targets) <= anchors


@pytest.mark.unit
def test_anchor_on_image_block_survives(tmp_path):
    """Figure ids live on image blocks; those chunks were appended without
    anchor_keys, so links to figures resolved to nothing. (#62)"""
    from kfxgen.inline_style import make_link_flag

    gen = NativeKFXGenerator()
    chapters = [
        {
            "title": "Ch",
            "text": "see figure",
            "blocks": [
                {
                    "text": "see figure",
                    "spans": [(0, 3, frozenset({make_link_flag("c.xhtml#fig3")}))],
                    "anchor_keys": [],
                },
                {
                    "text": "\x00IMG\x01img.jpg\x01alt\x00",
                    "spans": [],
                    "anchor_keys": ["c.xhtml#fig3"],
                },
            ],
        }
    ]
    gen.generate_full_book(
        title="T",
        author="A",
        chapters=chapters,
        images={"img.jpg": b"\xff\xd8\xff\xe0" + b"\x00" * 100},
        output_path=str(tmp_path / "o.kfx"),
    )
    targets = _collect_link_targets(gen)
    assert targets, "link to a figure anchor was dropped entirely"


def IS_180():
    from kfxgen.kfxlib_minimal.ion import IS

    return IS("$180")


def _collect_link_targets(gen):
    from kfxgen.kfxlib_minimal.ion import IS

    out = []
    for f in gen.fragments:
        if str(f.ftype) != "$259":
            continue
        v = f.value.value if hasattr(f.value, "value") else f.value
        for e in iter_entries(v.get(IS("$146")) or []):
            for sp in e.get(IS("$142")) or []:
                if IS("$179") in sp:
                    out.append(str(sp[IS("$179")]))
    return out


# ── #64: chapter opener split across blocks ──────────────────────────────────


def _first_texts(gen, storyline):
    from kfxgen.kfxlib_minimal.ion import IS

    txt = {}
    for f in gen.fragments:
        if str(f.ftype) == "$145":
            v = f.value.value if hasattr(f.value, "value") else f.value
            txt[str(f.fid)] = [
                x for x in (v.get(IS("$146")) or []) if isinstance(x, str)
            ]
    for f in gen.fragments:
        if str(f.ftype) != "$259" or str(f.fid) != storyline:
            continue
        v = f.value.value if hasattr(f.value, "value") else f.value
        out = []
        for e in iter_entries(v.get(IS("$146")) or []):
            if IS("$145") not in e:
                continue
            ref = e[IS("$145")]
            key = IS("$4") if IS("$4") in ref else IS("name")
            n = str(ref[key])
            i = ref[IS("$403")]
            out.append(txt[n][i] if i < len(txt[n]) else "")
        return out
    return []


@pytest.mark.unit
def test_split_number_and_title_not_repeated_after_heading(tmp_path):
    """#64: publishers often put the numeral and the title in separate elements.
    The single-block strip missed that, so the synthesized heading was added on
    top of the book's own opener and the chapter name appeared twice."""
    gen = NativeKFXGenerator()
    chapters = [
        {
            "title": "3. Chapter Title Here",
            "text": "3\n\nChapter Title Here\n\nBody text follows.",
            "blocks": [
                {"text": "3", "spans": [], "anchor_keys": []},
                {"text": "Chapter Title Here", "spans": [], "anchor_keys": []},
                {"text": "Body text follows.", "spans": [], "anchor_keys": []},
            ],
        }
    ]
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    texts = _first_texts(gen, "l0")
    # The book's two blocks, as it writes them (#552; one heading on two
    # lines since #409, the label before that).
    assert texts[:2] == ["3", "Chapter Title Here"], "opener missing"
    assert "Chapter Title Here" not in texts[2:], (
        f"chapter title repeated in body: {texts}"
    )
    assert "Body text follows." in texts, "body text was eaten"


@pytest.mark.unit
def test_single_block_title_strip_still_works(tmp_path):
    gen = NativeKFXGenerator()
    chapters = [
        {
            "title": "Chapter One",
            "text": "Chapter One\n\nBody.",
            "blocks": [
                {"text": "Chapter One", "spans": [], "anchor_keys": []},
                {"text": "Body.", "spans": [], "anchor_keys": []},
            ],
        }
    ]
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    texts = _first_texts(gen, "l0")
    assert texts.count("Chapter One") == 1, texts


@pytest.mark.unit
def test_body_text_matching_title_words_is_not_eaten(tmp_path):
    """Guard against over-eager consumption: leading blocks must reconstruct the
    title exactly, not merely start with the same words."""
    gen = NativeKFXGenerator()
    chapters = [
        {
            "title": "5. War",
            "text": "5\n\nWar and its causes were debated.",
            "blocks": [
                {"text": "5", "spans": [], "anchor_keys": []},
                {
                    "text": "War and its causes were debated.",
                    "spans": [],
                    "anchor_keys": [],
                },
            ],
        }
    ]
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    texts = _first_texts(gen, "l0")
    assert "War and its causes were debated." in texts, (
        f"body paragraph was wrongly consumed as part of the title: {texts}"
    )


@pytest.mark.unit
def test_superscript_metrics_env_override(monkeypatch):
    """#68: the size stays tunable without a rebuild. The offset is not ours
    to set any more — `$44` hands that to the device (#123)."""
    from kfxgen import native_generator as ng

    assert ng.superscript_metrics() == (0.75, ng.BASELINE_STYLE_SUPER)
    monkeypatch.setenv("KFXGEN_SUPERSCRIPT_FONT_SIZE", "0.8")
    assert ng.superscript_metrics() == (0.8, ng.BASELINE_STYLE_SUPER)


@pytest.mark.unit
def test_subscript_metrics_env_override(monkeypatch):
    from kfxgen import native_generator as ng

    assert ng.subscript_metrics() == (0.75, ng.BASELINE_STYLE_SUB)
    monkeypatch.setenv("KFXGEN_SUBSCRIPT_FONT_SIZE", "0.6")
    assert ng.subscript_metrics() == (0.6, ng.BASELINE_STYLE_SUB)


@pytest.mark.unit
def test_invalid_env_falls_back_to_default(monkeypatch):
    from kfxgen import native_generator as ng

    monkeypatch.setenv("KFXGEN_SUPERSCRIPT_FONT_SIZE", "not-a-number")
    assert ng.superscript_metrics()[0] == 0.75


@pytest.mark.unit
@pytest.mark.parametrize(
    "name", ["KFXGEN_SUPERSCRIPT_SHIFT_PCT", "KFXGEN_SUBSCRIPT_SHIFT_PCT"]
)
@pytest.mark.parametrize(
    "has_raised_text", [True, False], ids=["with-raised-text", "no-raised-text"]
)
def test_retired_shift_env_warns_once_per_book(
    monkeypatch, caplog, name, has_raised_text
):
    """#123 removed the numeric shift, so these two can no longer change
    anything. Ignoring them would leave a documented knob that silently does
    nothing — the failure mode this codebase keeps paying for.

    Both halves matter and an earlier draft got both wrong by warning from the
    metrics functions instead. Those run once per emphasis run, so a
    footnote-heavy book emitted one identical warning per superscript; and a
    book with no raised text never called them, so the variable was ignored in
    silence. Warning from `generate_full_book` fires exactly once and fires
    regardless of content.
    """
    import logging

    from kfxgen.inline_style import FLAG_SUPER

    from kfxgen import native_generator as ng

    monkeypatch.setenv(name, "50")
    blocks = (
        [{"text": "note", "spans": [(3, 1, frozenset({FLAG_SUPER}))]}] * 40
        if has_raised_text
        else [{"text": "plain prose", "spans": []}]
    )
    gen = ng.NativeKFXGenerator()
    with caplog.at_level(logging.WARNING):
        gen.generate_full_book(
            title="T",
            author="A",
            chapters=[{"title": "Ch", "text": "x", "blocks": blocks}],
        )

    hits = [r for r in caplog.records if name in r.getMessage()]
    assert hits, f"setting {name} produced no warning; it now does nothing silently"
    assert len(hits) == 1, (
        f"{len(hits)} warnings for one book — this used to fire once per raised "
        "run, which buried the log on a footnote-heavy book"
    )


# --- $145 content-fragment size cap (#37) ----------------------------------
#
# Upstream kfxlib enforces the cap in `yj_structure.py`:
#
#     content_bytes = 0
#     for content in fragment.value["$146"][:-1]:
#         content_bytes += len(content.encode("utf8"))
#     if content_bytes >= MAX_CONTENT_FRAGMENT_SIZE:   # 8192
#         log.error("Content %s: %d bytes exceeds maximum ...")
#
# Two details drive every test below and were not in the original #37 design:
# the LAST string of a fragment is excluded from the total, and the comparison
# is `>=`, so a fragment measuring exactly 8192 is already an error.


def _upstream_content_bytes(strings):
    """The metric upstream kfxlib actually applies: sum of UTF-8 bytes over
    every string except the last."""
    return sum(len(s.encode("utf-8")) for s in strings[:-1])


@pytest.mark.unit
def test_pack_content_keeps_every_group_under_the_cap():
    from kfxgen.native_generator import pack_content_fragments

    strings = ["x" * 1000] * 40  # 40 KB, far over one fragment's budget
    groups, refs = pack_content_fragments(strings, start_index=1)

    assert len(groups) > 1, "40 KB of text must not land in a single fragment"
    for name, group in groups:
        assert _upstream_content_bytes(group) < 8192, (
            f"{name} is {_upstream_content_bytes(group)} bytes — upstream errors at >= 8192"
        )


@pytest.mark.unit
def test_pack_content_refs_address_the_original_strings():
    """Every input string must be reachable through its ref, in order — a
    packer that loses or reorders content silently corrupts the book."""
    from kfxgen.native_generator import pack_content_fragments

    strings = [f"para {i} " + "y" * 600 for i in range(30)]
    groups, refs = pack_content_fragments(strings, start_index=1)

    by_name = dict(groups)
    assert len(refs) == len(strings)
    for original, (name, local_index) in zip(strings, refs):
        assert by_name[name][local_index] == original


@pytest.mark.unit
def test_pack_content_budgets_on_bytes_not_characters():
    """CJK is 3 bytes/char. A character-budgeted packer passes this and still
    emits fragments upstream rejects."""
    from kfxgen.native_generator import pack_content_fragments

    strings = ["月" * 1000] * 6  # 3000 bytes each
    groups, _refs = pack_content_fragments(strings, start_index=1)

    for name, group in groups:
        assert _upstream_content_bytes(group) < 8192, f"{name} over cap on CJK"


@pytest.mark.unit
def test_pack_content_splits_at_exactly_the_cap():
    """Boundary: upstream uses `>=`, so a non-final total of exactly 8192 is
    an error, not the last passing value."""
    from kfxgen.native_generator import pack_content_fragments

    # Two strings of 4096 bytes then a third: if both 4096s were kept as
    # non-final in one group the total is exactly 8192 — must not happen.
    groups, _refs = pack_content_fragments(["z" * 4096] * 3, start_index=1)
    for name, group in groups:
        assert _upstream_content_bytes(group) < 8192, (
            f"{name} totals exactly the cap; upstream errors at >= 8192"
        )


@pytest.mark.unit
def test_pack_content_keeps_an_oversized_single_string():
    """A single chunk larger than the cap is still conformant alone, because
    the final string is not counted. It must never be dropped or truncated."""
    from kfxgen.native_generator import pack_content_fragments

    giant = "q" * 50000
    groups, refs = pack_content_fragments([giant], start_index=1)

    assert len(groups) == 1
    assert dict(groups)[refs[0][0]][refs[0][1]] == giant
    assert _upstream_content_bytes(dict(groups)[refs[0][0]]) < 8192


@pytest.mark.unit
def test_pack_content_single_group_keeps_the_base_name():
    """A chapter that fits in one fragment must still be named `content_N`
    with no suffix, so short books stay byte-identical to today's output."""
    from kfxgen.native_generator import pack_content_fragments

    groups, refs = pack_content_fragments(["short para"], start_index=7)
    assert [name for name, _ in groups] == ["content_7"]
    assert refs == [("content_7", 0)]


@pytest.mark.unit
def test_pack_content_still_yields_a_fragment_for_a_textless_chapter():
    """An image-only chapter (a synthetic cover) has owned an empty $145 since
    #2. Returning no group would drop that fragment and move bytes in
    device-verified output for a reason unrelated to the size cap."""
    from kfxgen.native_generator import pack_content_fragments

    groups, refs = pack_content_fragments([], start_index=3)
    assert groups == [("content_3", [])]
    assert refs == []


# ── #79: $266 anchors carry the marker's offset within its paragraph ─────────


def _round_trip_chapters(body_text, marker_offset, note_text="1. The note."):
    """A chapter whose marker sits at `marker_offset`, and an endnote that
    links back to it — both halves of the round trip."""
    from kfxgen.inline_style import FLAG_SUPER, make_link_flag

    marker = frozenset({FLAG_SUPER, make_link_flag("endnotes.xhtml#note1")})
    back = frozenset({make_link_flag("chapter_001.xhtml#ref1")})
    return [
        {
            "title": "Chapter One",
            "text": body_text,
            "blocks": [
                {
                    "text": body_text,
                    "spans": [(marker_offset, 1, marker)],
                    "anchor_keys": ["chapter_001.xhtml#ref1"],
                    "anchor_offsets": {"chapter_001.xhtml#ref1": marker_offset},
                }
            ],
        },
        {
            "title": "Endnotes",
            "text": note_text,
            "blocks": [
                {
                    "text": note_text,
                    "spans": [(0, 2, back)],
                    "anchor_keys": ["endnotes.xhtml#note1"],
                    "anchor_offsets": {"endnotes.xhtml#note1": 0},
                }
            ],
        },
    ]


def _anchor_fragments(gen):
    """{anchor name: (position, offset or None)} for every $266."""
    from kfxgen.kfxlib_minimal.ion import IS

    out = {}
    for f in gen.fragments:
        if str(f.ftype) != "$266":
            continue
        v = f.value.value if hasattr(f.value, "value") else f.value
        target = v[IS("$183")]
        out[str(v[IS("$180")])] = (
            target[IS("$155")],
            target.get(IS("$143")),
        )
    return out


def _anchor_named_by_return_link(gen):
    """The anchor the endnote's return link points at."""
    from kfxgen.kfxlib_minimal.ion import IS

    for _entry, span in _link_spans(gen):
        name = str(span[IS("$179")])
        if name.startswith("body_anchor"):
            frags = _anchor_fragments(gen)
            if name in frags:
                yield name, frags[name]


@pytest.mark.unit
def test_anchor_carries_marker_offset_within_its_paragraph(tmp_path):
    """A return link must land on the marker, not the paragraph's first line."""
    body = "Prose that runs on for a while before the marker appears.X"
    offset = len(body) - 1
    gen = NativeKFXGenerator()
    gen.generate_full_book(
        title="T",
        author="A",
        chapters=_round_trip_chapters(body, offset),
        output_path=str(tmp_path / "o.kfx"),
    )
    found = dict(_anchor_named_by_return_link(gen))
    assert found, "No body anchor was reachable from the endnote's return link"
    offsets = {off for _pos, off in found.values()}
    assert offset in offsets, f"Expected an anchor at offset {offset}, got {offsets}"


@pytest.mark.unit
def test_anchor_at_paragraph_start_omits_the_offset_field(tmp_path):
    """Reference KFX omits $143 when the target is a paragraph start; keeping
    that shape leaves books without mid-paragraph markers byte-identical."""
    gen = NativeKFXGenerator()
    gen.generate_full_book(
        title="T",
        author="A",
        chapters=_round_trip_chapters("Marker first.", 0),
        output_path=str(tmp_path / "o.kfx"),
    )
    for _name, (_pos, off) in _anchor_fragments(gen).items():
        assert off is None, f"Expected no $143 for a paragraph-start anchor, got {off}"


@pytest.mark.unit
def test_return_links_are_reciprocal_with_their_markers(tmp_path):
    """The invariant the #79 bug broke: wherever a return link lands must be
    exactly where the marker that points at that note sits — same position AND
    same offset within it. Before the fix this held only for markers that
    happened to start their paragraph (975 of 1950 on a real book).

    Two markers share one paragraph here, which is the case that made the
    defect visible: both return links resolved to the paragraph's start, so
    they were indistinguishable.
    """
    from kfxgen.inline_style import FLAG_SUPER, make_link_flag
    from kfxgen.kfxlib_minimal.ion import IS

    prose = "Sentence carrying the argument onward. " * 8
    body = f"{prose}A{prose}B"
    first, second = len(prose), len(body) - 1
    chapters = [
        {
            "title": "Chapter One",
            "text": body,
            "blocks": [
                {
                    "text": body,
                    "spans": [
                        (
                            first,
                            1,
                            frozenset({FLAG_SUPER, make_link_flag("n.xhtml#a")}),
                        ),
                        (
                            second,
                            1,
                            frozenset({FLAG_SUPER, make_link_flag("n.xhtml#b")}),
                        ),
                    ],
                    "anchor_keys": ["c.xhtml#r1", "c.xhtml#r2"],
                    "anchor_offsets": {"c.xhtml#r1": first, "c.xhtml#r2": second},
                }
            ],
        },
        {
            "title": "Endnotes",
            "text": "1. First note.\n\n2. Second note.",
            "blocks": [
                {
                    "text": "1. First note.",
                    "spans": [(0, 2, frozenset({make_link_flag("c.xhtml#r1")}))],
                    "anchor_keys": ["n.xhtml#a"],
                    "anchor_offsets": {"n.xhtml#a": 0},
                },
                {
                    "text": "2. Second note.",
                    "spans": [(0, 2, frozenset({make_link_flag("c.xhtml#r2")}))],
                    "anchor_keys": ["n.xhtml#b"],
                    "anchor_offsets": {"n.xhtml#b": 0},
                },
            ],
        },
    ]

    gen = NativeKFXGenerator()
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )

    anchors = {}
    for f in gen.fragments:
        if str(f.ftype) != "$266":
            continue
        v = f.value.value if hasattr(f.value, "value") else f.value
        t = v[IS("$183")]
        anchors[str(v[IS("$180")])] = (t[IS("$155")], t.get(IS("$143")) or 0)

    # (position, offset) of every marker, keyed by the anchor it points at.
    marker_at = {}
    for entry, span in _link_spans(gen):
        marker_at.setdefault(str(span[IS("$179")]), []).append(
            (entry[IS("$155")], span.get(IS("$143")) or 0)
        )

    checked = 0
    for anchor_name, landing in anchors.items():
        # Which markers point back at the paragraph this anchor lands on?
        back = [
            name
            for name, sites in marker_at.items()
            if any(pos == landing[0] for pos, _off in sites)
        ]
        for name in back:
            if anchors.get(name, (None,))[0] != marker_at[anchor_name][0][0]:
                continue  # not a round trip between these two paragraphs
            sites = [s for s in marker_at[name] if s[0] == landing[0]]
            assert landing in sites, (
                f"{anchor_name} lands at {landing}, but the marker pointing "
                f"back at that paragraph sits at {sites}"
            )
            checked += 1
    assert checked >= 2, f"Expected both round trips to be checked, got {checked}"


# ── #115: subscript font size is tunable on its own ──────────────────────────
#
# Neither test above ever set a font-size variable while checking subscripts,
# so nothing pinned which variable subscript size followed. It followed
# KFXGEN_SUPERSCRIPT_FONT_SIZE, meaning a device that rendered superscripts
# too small could only be corrected by resizing every subscript too — and the
# variable name gave no hint of it.


@pytest.mark.unit
def test_subscript_font_size_has_its_own_variable(monkeypatch):
    """The gap #115 was filed for: subscripts need a dial of their own."""
    from kfxgen import native_generator as ng

    monkeypatch.setenv("KFXGEN_SUBSCRIPT_FONT_SIZE", "0.6")
    assert ng.subscript_metrics()[0] == 0.6
    # ...and it must not drag superscripts along with it.
    assert ng.superscript_metrics()[0] == 0.75


@pytest.mark.unit
def test_superscript_variable_still_moves_both(monkeypatch):
    """Backwards compatibility: the single-knob behaviour is unchanged.

    `KFXGEN_SUPERSCRIPT_FONT_SIZE` shipped in 5.x as the only size dial, and
    anyone using it today is implicitly resizing both. Silently narrowing it to
    superscripts would change their output without warning.
    """
    from kfxgen import native_generator as ng

    monkeypatch.setenv("KFXGEN_SUPERSCRIPT_FONT_SIZE", "0.8")
    assert ng.superscript_metrics()[0] == 0.8
    assert ng.subscript_metrics()[0] == 0.8, (
        "the superscript variable must still move subscripts when no subscript "
        "variable is set, or existing setups silently change behaviour"
    )


@pytest.mark.unit
def test_subscript_variable_wins_over_superscript(monkeypatch):
    """When both are set the specific one must win, or the new dial is inert."""
    from kfxgen import native_generator as ng

    monkeypatch.setenv("KFXGEN_SUPERSCRIPT_FONT_SIZE", "0.8")
    monkeypatch.setenv("KFXGEN_SUBSCRIPT_FONT_SIZE", "0.6")
    assert ng.superscript_metrics()[0] == 0.8
    assert ng.subscript_metrics()[0] == 0.6


@pytest.mark.unit
def test_sub_and_super_defaults_are_both_device_verified_values():
    """Both defaults are device-verified: size 0.75 (#67) and the `$44`
    direction (#123, Paperwhite 5.19.2).

    Pinned because the code comment claimed for months that the subscript
    shift was *not* device-verified, which is the kind of stale record that
    invites someone to change a value the hardware already settled. The shift
    percentages this once also covered were retired in #123 — the device
    computes the offset now — so only size and direction remain to pin.
    """
    from kfxgen import native_generator as ng

    assert ng.superscript_metrics() == (0.75, ng.BASELINE_STYLE_SUPER)
    assert ng.subscript_metrics() == (0.75, ng.BASELINE_STYLE_SUB)


@pytest.mark.tier1
@pytest.mark.unit
class TestLandmarkFollowsTheFirstListedChapter:
    """A book with no cover writes no landmark at all, as Kindle Previewer
    4.0.3 writes none (#460). It had one naming the first *listed* nav entry
    (#143), so omitting a chapter from the TOC moved where the book opened;
    now neither the TOC nor `_omit_from_toc` moves it.
    """

    def _landmark_title(self, chapters):
        import re

        gen = NativeKFXGenerator()
        path = tempfile.mktemp(suffix=".kfx")
        try:
            gen.generate_full_book("T", "A", chapters, output_path=path)
            frags = load_fragments(Path(path))
            for f in by_type(frags, "$389"):
                s = pprint.pformat(val(f), width=10**6)
                m = re.search(r"\$391:: \{\$235: \$236.*?\}\]\}", s)
                if not m:
                    return None
                t = re.search(r"\$244: '((?:[^'\\]|\\.)*)'", m.group(0))
                return t.group(1) if t else None
        finally:
            if os.path.exists(path):
                os.unlink(path)

    def test_landmark_names_the_first_listed_chapter(self):
        chapters = [
            {"title": "Front Matter", "text": "Boilerplate."},
            {"title": "Chapter 1", "text": "Body."},
        ]
        assert self._landmark_title(chapters) is None

    def test_omitting_the_first_chapter_moves_the_landmark(self):
        chapters = [
            {"title": "Front Matter", "text": "Boilerplate.", "_omit_from_toc": True},
            {"title": "Chapter 1", "text": "Body."},
        ]
        assert self._landmark_title(chapters) is None


@pytest.mark.tier1
@pytest.mark.unit
class TestCoverLandmarkMarksTheCover:
    """The $233 landmark names the cover section when the book has one (#160).

    Kindle Previewer 3.106 points it at the cover section, labelled
    'cover-nav-unit', and the device draws that page as a full-screen cover,
    outside the margin setting. kfxgen pointed it at the first chapter, so the
    cover sat inside the margins. On a Paperwhite 11th gen at the widest
    margins, fixing only this landmark turned an inset cover into a
    full-screen one.
    """

    def _landmarks_and_cover_section(self, cover):
        from tests._helpers import jpeg_of

        gen = NativeKFXGenerator()
        path = tempfile.mktemp(suffix=".kfx")
        chapters = [
            {"title": "Chapter One", "text": "Body."},
            {"title": "Chapter Two", "text": "More."},
        ]
        try:
            gen.generate_full_book(
                "T",
                "A",
                chapters,
                output_path=path,
                cover_image=jpeg_of(1236, 1648) if cover else None,
            )
            frags = load_fragments(Path(path))
        finally:
            if os.path.exists(path):
                os.unlink(path)
        (nav,) = by_type(frags, "$389")
        containers = val(nav)[0][IS("$392")]
        landmarks = [c for c in containers if str(c.value[IS("$235")]) == "$236"]
        sections = {str(f.fid): val(f) for f in by_type(frags, "$260")}
        c0 = sections["c0"][IS("$141")][0]
        return (landmarks[0].value[IS("$247")] if landmarks else None), c0

    def test_cover_landmark_points_at_the_cover_section(self):
        (unit,), c0 = self._landmarks_and_cover_section(cover=True)
        assert str(unit.value[IS("$238")]) == "$233"
        assert unit.value[IS("$241")][IS("$244")] == "cover-nav-unit"
        assert unit.value[IS("$246")][IS("$155")] == c0[IS("$155")], (
            "the cover landmark must name the cover section's position, or the "
            "device lays the cover out as an ordinary page inside the margins"
        )

    def test_a_book_without_a_cover_has_no_landmark(self):
        """As Kindle Previewer 4.0.3 writes it (#460)."""
        units, _c0 = self._landmarks_and_cover_section(cover=False)
        assert units is None


@pytest.mark.tier1
@pytest.mark.unit
class TestImageWidthFollowsIntrinsicSize:
    """#145: every image that was not classified `page` or `small` was given
    `$56: 9.626%` — a width under a tenth of the text column. 55% of corpus
    images landed there, including 10 covers, and on a device they render as
    slivers.

    The number was not invented: it was copied from a jhowell reference file
    for a 1090x92 horizontal rule, where a small fraction is right. It became
    the default for every illustration between 300 and 600 pixels.

    Amazon sizes each image from its own pixel width against a 496px text
    column, capped at full width. Decoding Kindle Previewer output for seven
    books, `min(100, px / 496 * 100)` reproduces **1,411 of 1,422** percent
    widths (99.2%); the rest are 7 entries against a 480px reference, one
    against 729, and 3 small images given 100% anyway.
    """

    REF = 512.0

    def _widths(self, dims):
        """{resource pixel width: emitted CSS width} for a book of images."""
        gen = NativeKFXGenerator()
        path = tempfile.mktemp(suffix=".kfx")
        images, text = {}, []
        for i, (w, h) in enumerate(dims):
            name = f"i{i}.png"
            images[name] = _png_bytes(w, h)
            text.append(f"\x00IMG\x01{name}\x01\x00")
        chapters = [{"title": "One", "text": "\n\n".join(text)}]
        try:
            gen.generate_full_book("T", "A", chapters, output_path=path, images=images)
            frags = load_fragments(Path(path))
            styles = {}
            for f in by_type(frags, "$157"):
                v = val(f)
                wv = v.get(IS("$56")) if hasattr(v, "get") else None
                if wv is not None and hasattr(wv, "get"):
                    unit = "%" if str(wv.get(IS("$306"))) == "$314" else "em"
                    styles[str(getattr(f, "fid", ""))] = (
                        float(wv.get(IS("$307"))),
                        unit,
                    )
            got = []

            def walk(x):
                if hasattr(x, "get") and hasattr(x, "keys"):
                    if x.get(IS("$175")) is not None:
                        got.append(styles.get(str(x.get(IS("$157")) or "")))
                    if x.get(IS("$146")) is not None:
                        walk(x.get(IS("$146")))
                elif isinstance(x, list):
                    for y in x:
                        walk(y)

            for f in by_type(frags, "$259"):
                walk(val(f))
            return got
        finally:
            if os.path.exists(path):
                os.unlink(path)

    def test_a_half_column_image_gets_half_the_width(self):
        (got,) = self._widths([(256, 400)])
        assert got == (50.0, "%")

    def test_an_image_wider_than_the_column_is_capped(self):
        (got,) = self._widths([(992, 400)])
        assert got == (100.0, "%")

    def test_a_mid_size_image_is_no_longer_a_sliver(self):
        """The reported case: 512x206 rendered at 9.626%."""
        (got,) = self._widths([(512, 206)])
        assert got[1] == "%"
        assert got[0] > 90.0, f"still tiny: {got}"

    def test_a_cover_sized_image_nearly_fills_the_column(self):
        """462x700 is under 600 wide, so it used to fall through to 9.626%."""
        (got,) = self._widths([(462, 700)])
        assert 90.0 < got[0] <= 100.0

    def test_small_pictures_are_sized_by_their_width(self):
        """Kindle Previewer 4.0.3 sizes a picture alone in its paragraph by
        its pixel width at any size: no fixed 3em square for one up to 300 px,
        which also stretched a non-square one (#462)."""
        dims = [(48, 48), (222, 222), (300, 220), (220, 300)]
        got = self._widths(dims)
        assert got == [(round(w / self.REF * 100, 3), "%") for w, _ in dims]

    def test_no_image_is_given_the_old_fixed_fraction(self):
        got = self._widths([(512, 206), (462, 700), (1200, 900), (150, 150)])
        assert not any(g[0] == 9.626 for g in got if g), got

    def test_distinct_sizes_get_distinct_widths(self):
        got = self._widths([(256, 400), (128, 400), (512, 400)])
        assert [g[0] for g in got] == [50.0, 25.0, 100.0]


@pytest.mark.tier1
@pytest.mark.unit
class TestImagesSharingABasename:
    """`a/pic.jpg` and `b/pic.jpg` are two pictures, not one.

    `image_resources` was keyed by basename alone, and on a collision it kept
    the first entry, so both references resolved to `img_0`: the reader saw
    the first picture twice, and `img_1` was emitted and never referenced.
    """

    @staticmethod
    def _token(href):
        return f"\x00IMG\x01{href}\x01\x00"

    def _content_image_refs(self, text, images):
        path = tempfile.mktemp(suffix=".kfx")
        try:
            NativeKFXGenerator().generate_full_book(
                "T",
                "A",
                [{"title": "Ch", "text": text}],
                output_path=path,
                images=images,
            )
            frags = load_fragments(path)
            n_resources = len(by_type(frags, "$164"))
            refs = [
                str(ref)
                for story in by_type(frags, "$259")
                for ref in walk_for_key(val(story), "$175")
            ]
        finally:
            if os.path.exists(path):
                os.unlink(path)
        return n_resources, refs

    def test_two_images_sharing_a_basename_render_as_two_different_images(self):
        # Asserted on the content references, not the resource count: both
        # resources were always emitted, so counting $164 cannot tell a
        # working lookup from a broken one.
        n, refs = self._content_image_refs(
            f"A {self._token('a/pic.jpg')} B {self._token('b/pic.jpg')} C.",
            {"a/pic.jpg": MINIMAL_JPEG, "b/pic.jpg": MINIMAL_JPEG},
        )
        assert n == 2
        assert refs == ["img_0", "img_1"], (
            "both references resolved to the same resource: a basename "
            "collision is printing one image where two were meant"
        )

    def test_an_href_matching_no_manifest_key_still_falls_back_to_the_basename(self):
        # Exact-match-only would turn a wrong-image bug into a missing-image
        # bug, which is worse.
        n, refs = self._content_image_refs(
            f"X {self._token('deep/nested/pic.jpg')} Y.",
            {"images/pic.jpg": MINIMAL_JPEG},
        )
        assert refs == ["img_0"]

    def test_a_root_image_named_as_another_images_basename_keeps_its_own_picture(
        self,
    ):
        # `images/pic.jpg` first claims the basename key "pic.jpg"; the
        # book's own root-level `pic.jpg` must still find itself by its exact
        # href, or both references point at the first picture's resource.
        n, refs = self._content_image_refs(
            f"A {self._token('images/pic.jpg')} B {self._token('pic.jpg')} C.",
            {"images/pic.jpg": MINIMAL_JPEG, "pic.jpg": MINIMAL_JPEG},
        )
        assert n == 2
        assert refs == ["img_0", "img_1"]


@pytest.mark.tier1
@pytest.mark.unit
class TestImageReferenceMatching:
    """How an image token finds its resource (#195).

    Measured on a 200-book sample of a real library: one book referenced 20
    images with a literal name where the manifest spelled it percent-encoded,
    and lost 19 of them. A cleanly resolved reference to a missing file fell
    back to another image with the same filename and printed the wrong picture.
    """

    @staticmethod
    def _token(href):
        return f"\x00IMG\x01{href}\x01\x00"

    def _refs(self, hrefs, images, resolved_image_refs=False):
        text = " ".join(f"w {self._token(h)}" for h in hrefs) + " end."
        path = tempfile.mktemp(suffix=".kfx")
        try:
            NativeKFXGenerator().generate_full_book(
                "T",
                "A",
                [{"title": "Ch", "text": text}],
                output_path=path,
                images=images,
                resolved_image_refs=resolved_image_refs,
            )
            data = Path(path).read_bytes()
            frags = load_fragments(path)
            refs = [
                str(ref)
                for story in by_type(frags, "$259")
                for ref in walk_for_key(val(story), "$175")
            ]
        finally:
            if os.path.exists(path):
                os.unlink(path)
        assert b"\x00IMG\x01" not in data, "an image token leaked into the output"
        return refs

    def test_a_literal_reference_finds_a_percent_encoded_manifest_name(self):
        # The direction the library sample hit: 19 images lost in one book.
        assert self._refs(["a/pic one.jpg"], {"a/pic%20one.jpg": MINIMAL_JPEG}) == [
            "img_0"
        ]

    def test_a_percent_encoded_reference_finds_a_literal_manifest_name(self):
        assert self._refs(
            ["a/%E3%83%94%E3%82%AF.jpg"], {"a/ピク.jpg": MINIMAL_JPEG}
        ) == ["img_0"]

    def test_a_query_string_does_not_lose_the_image(self):
        assert self._refs(["a/pic.jpg?v=2"], {"a/pic.jpg": MINIMAL_JPEG}) == ["img_0"]

    def test_a_resolved_reference_to_a_missing_file_shows_no_image(self):
        # Before: fell back by filename and printed b/pic.jpg in its place.
        assert (
            self._refs(
                ["a/pic.jpg"], {"b/pic.jpg": MINIMAL_JPEG}, resolved_image_refs=True
            )
            == []
        )

    def test_a_resolved_reference_to_a_rejected_image_shows_no_image(self):
        refs = self._refs(
            ["a/pic.jpg", "b/pic.jpg"],
            {"a/pic.jpg": b"PK\x03\x04not an image", "b/pic.jpg": MINIMAL_JPEG},
            resolved_image_refs=True,
        )
        assert refs == ["img_0"], "only b/pic.jpg should display, once"

    def test_an_unresolvable_reference_still_falls_back_by_filename(self):
        # A source that escapes the book root cannot be resolved; converter
        # passes it through raw. The filename is then the only lead, and in
        # the library sample it found the right image.
        assert self._refs(
            ["../../images/pic.jpg"],
            {"OEBPS/images/pic.jpg": MINIMAL_JPEG},
            resolved_image_refs=True,
        ) == ["img_0"]

    def test_callers_that_do_not_resolve_keep_the_filename_fallback(self):
        # research/convert_epub_to_kfx.py builds tokens from raw sources.
        assert self._refs(
            ["images/pic.jpg"], {"OEBPS/images/pic.jpg": MINIMAL_JPEG}
        ) == ["img_0"]


def _table_block(rows, own_keys=()):
    """A converter-shaped native table block (#219); rows are lists of cell texts."""
    return {
        "type": "table",
        "text": "\n".join(" ".join(r) for r in rows),
        "spans": [],
        "block_style": None,
        "anchor_ids": [],
        "anchor_keys": list(own_keys),
        "anchor_offsets": {},
        "table": {
            "anchor_ids": [],
            "anchor_keys": list(own_keys),
            "anchor_offsets": {},
            "rows": [
                {
                    "group": "body",
                    "anchor_ids": [],
                    "anchor_keys": [],
                    "cells": [
                        {
                            "text": t,
                            "spans": [],
                            "anchor_ids": [],
                            "anchor_keys": [],
                            "anchor_offsets": {},
                            "block_style": None,
                            "header": False,
                            "colspan": 1,
                            "rowspan": 1,
                        }
                        for t in r
                    ],
                }
                for r in rows
            ],
        },
    }


def _content(blocks, title="Chapter"):
    gen = NativeKFXGenerator()
    return gen._build_chapter_content([{"title": title, "text": "x", "blocks": blocks}])


@pytest.mark.unit
def test_table_emits_marker_chunks_around_cells():
    ch = _content(
        [{"text": "Before.", "spans": []}, _table_block([["a", "b"], ["c", "d"]])]
    )
    kinds = [(c["type"], c.get("node"), c.get("text")) for c in ch["all_chunks"]]
    assert kinds == [
        ("text", None, "Chapter"),
        ("text", None, "Before."),
        ("open", "table", None),
        ("open", "body", None),
        ("open", "row", None),
        ("text", None, "a"),
        ("text", None, "b"),
        ("close", None, None),
        ("open", "row", None),
        ("text", None, "c"),
        ("text", None, "d"),
        ("close", None, None),
        ("close", None, None),
        ("close", None, None),
    ]


@pytest.mark.unit
def test_close_markers_take_no_position_and_opens_take_one():
    ch = _content([_table_block([["a"]])])
    pos = [(c["type"], p) for c, p in zip(ch["all_chunks"], ch["chunk_positions"])]
    assert [p is None for t, p in pos if t == "close"] == [True, True, True]
    assert all(p is not None for t, p in pos if t != "close")
    real = [p for _, p in pos if p is not None]
    assert real == sorted(real) and len(set(real)) == len(real)


@pytest.mark.unit
def test_empty_cell_is_still_a_cell():
    """With nothing in it, as Kindle Previewer writes it (#480)."""
    ch = _content([_table_block([["a", "", "c"]])])
    cells = [c for c in ch["all_chunks"] if "cell" in c]
    assert [c.get("text", c["type"]) for c in cells] == ["a", "open", "c"]


@pytest.mark.unit
def test_chapter_start_skips_container_markers():
    # Review Focus 2: a chapter whose heading is omitted and whose first
    # content is a table must still target a text leaf, never a container.
    gen = NativeKFXGenerator()
    ch = gen._build_chapter_content(
        [
            {
                "title": "T",
                "text": "x",
                "_omit_title_heading": True,
                "blocks": [_table_block([["a"]])],
            }
        ]
    )
    first = ch["chapter_start_positions"][0]
    idx = ch["chunk_positions"].index(first)
    assert ch["all_chunks"][idx]["type"] == "text"


@pytest.mark.unit
def test_chapter_whose_only_table_has_no_cells_still_starts_on_text():
    # A heading-less chapter whose table has a row but no cells emits only
    # container markers; the placeholder must still give it a text leaf so
    # its TOC target is never a container (the 5.3.0 lesson, #219).
    gen = NativeKFXGenerator()
    ch = gen._build_chapter_content(
        [
            {
                "title": "T",
                "text": "x",
                "_omit_title_heading": True,
                "blocks": [_table_block([[]])],
            }
        ]
    )
    first = ch["chapter_start_positions"][0]
    idx = ch["chunk_positions"].index(first)
    assert ch["all_chunks"][idx]["type"] == "text"


@pytest.mark.unit
def test_row_groups_open_and_close_in_order():
    block = _table_block([["h"], ["b"], ["f"]])
    for row, group in zip(block["table"]["rows"], ("head", "body", "foot")):
        row["group"] = group
    ch = _content([block])
    kinds = [(c["type"], c.get("node"), c.get("text")) for c in ch["all_chunks"]]
    assert kinds[1:] == [
        ("open", "table", None),
        ("open", "head", None),
        ("open", "row", None),
        ("text", None, "h"),
        ("close", None, None),
        ("close", None, None),
        ("open", "body", None),
        ("open", "row", None),
        ("text", None, "b"),
        ("close", None, None),
        ("close", None, None),
        ("open", "foot", None),
        ("open", "row", None),
        ("text", None, "f"),
        ("close", None, None),
        ("close", None, None),
        ("close", None, None),
    ]


@pytest.mark.unit
def test_table_keys_go_on_the_first_row_not_the_table():
    # I5: the table's own keys (its id, anchors before it, the bare-filename
    # key) go on its first row, a `$279`, which Amazon uses as a link target;
    # the `$278` carries none. Row and cell keys stay where they are.
    block = _table_block([["a"], ["b"]], own_keys=("k_tbl", "k_row", "k_cell"))
    block["table"]["rows"][0]["anchor_keys"] = ["k_row"]
    block["table"]["rows"][0]["cells"][0]["anchor_keys"] = ["k_cell"]
    ch = _content([block])
    assert _open_keys(ch["all_chunks"]) == [
        ("table", []),
        ("body", None),
        ("row", ["k_tbl", "k_row"]),
        ("row", []),
    ]
    first_row = next(c for c in ch["all_chunks"] if c.get("node") == "row")
    assert first_row["anchor_offsets"] == {"k_tbl": 0, "k_row": 0}


@pytest.mark.unit
def test_carried_title_keys_skip_a_leading_table_open():
    # M5: a dropped title block's keys go on the chapter's first chunk. With
    # no heading and a table first, that chunk is the `$278`; they go on its
    # first row instead.
    gen = NativeKFXGenerator()
    ch = gen._build_chapter_content(
        [
            {
                "title": "Tides",
                "text": "x",
                # A heading omitted for another reason: since #284 a chapter
                # whose heading is suppressed keeps its title words.
                "_is_cover": True,
                "blocks": [
                    {"text": "Tides", "spans": [], "anchor_keys": ["k_title"]},
                    _table_block([["a"], ["b"]]),
                ],
            }
        ]
    )
    assert ch["all_chunks"][0].get("node") == "table"
    assert _open_keys(ch["all_chunks"]) == [
        ("table", []),
        ("body", None),
        ("row", ["k_title"]),
        ("row", []),
    ]


@pytest.mark.unit
def test_a_suppressed_heading_does_not_cut_the_title_words():
    # #284 review: with no heading printed, cutting the title from the first
    # block removed the book's own words and put nothing in their place.
    ch = NativeKFXGenerator()._build_chapter_content(
        [
            {
                "title": "notes",
                "text": "Notes\n\nThe note.",
                "_omit_title_heading": True,
                "blocks": [
                    {"text": "Notes", "spans": []},
                    {"text": "The note.", "spans": []},
                ],
            }
        ]
    )
    texts = [c["text"] for c in ch["all_chunks"] if c.get("type") == "text"]
    assert texts == ["Notes", "The note."]


def _storyline(tmp_path, blocks):
    gen = NativeKFXGenerator()
    out = tmp_path / "t.kfx"
    gen.generate_full_book(
        "T",
        "A",
        [{"title": "Chapter", "text": "x", "blocks": blocks}],
        output_path=str(out),
    )
    frags = load_fragments(out)
    story = [f for f in frags if str(f.ftype) == "$259"][-1]
    styles = {str(f.fid): val(f) for f in frags if str(f.ftype) == "$157"}
    return val(story)["$146"], styles


@pytest.mark.unit
def test_table_nests_like_amazons_minimal_table(tmp_path):
    top, styles = _storyline(
        tmp_path,
        [{"text": "Before.", "spans": []}, _table_block([["a1", "b1"], ["a2", "b2"]])],
    )
    table = top[2]
    assert str(table["$159"]) == "$278"
    assert table["$150"] is False
    assert [str(k) for k in table] == [
        "$155",
        "$159",
        "$157",
        "$150",
        "$456",
        "$457",
        "$629",
        "$630",
        "$146",
    ]
    (body,) = table["$146"]
    assert str(body["$159"]) == "$454" and set(map(str, body)) == {
        "$155",
        "$159",
        "$146",
    }
    rows = body["$146"]
    assert [str(r["$159"]) for r in rows] == ["$279", "$279"]
    assert all(set(map(str, r)) == {"$155", "$159", "$146"} for r in rows)
    cell = rows[0]["$146"][0]
    assert str(cell["$159"]) == "$269" and "$145" in cell
    cell_style = styles[str(cell["$157"])]
    assert str(cell_style["$633"]) == "$320"
    table_style = styles[str(table["$157"])]
    assert table_style["$83"] == 4286611584


def _paragraph_cell(texts, header=False, keys=None):
    """A converter-shaped cell holding several blocks (#261)."""
    keys = keys or {}
    return {
        "text": " ".join(texts),
        "spans": [],
        "anchor_ids": [],
        "anchor_keys": [],
        "anchor_offsets": {},
        "block_style": None,
        "header": header,
        "colspan": 1,
        "rowspan": 1,
        "paragraphs": [
            {
                "text": t,
                "spans": [],
                "block_style": None,
                "anchor_ids": [],
                "anchor_keys": [keys[t]] if t in keys else [],
                "anchor_offsets": {keys[t]: 0} if t in keys else {},
            }
            for t in texts
        ],
    }


def _first_cells(top):
    table = next(e for e in top if str(e["$159"]) == "$278")
    (body,) = table["$146"]
    return body["$146"][0]["$146"]


@pytest.mark.unit
def test_a_paragraph_cell_is_a_container_of_text_entries(tmp_path):
    # Kindle Previewer 4.0.1 on pg21053: a cell holding blocks is a $269
    # container with one $269 text entry per block (#261).
    block = _table_block([["a1", "b1"]])
    block["table"]["rows"][0]["cells"][0] = _paragraph_cell(["line one", "line two"])
    top, styles = _storyline(tmp_path, [block])
    cell, plain = _first_cells(top)
    assert str(cell["$159"]) == "$269" and "$145" not in cell
    assert [str(k) for k in cell] == ["$155", "$159", "$157", "$146"]
    assert [str(c["$159"]) for c in cell["$146"]] == ["$269", "$269"]
    assert all("$145" in c for c in cell["$146"])
    assert len({cell["$155"]} | {c["$155"] for c in cell["$146"]}) == 3
    assert str(plain["$159"]) == "$269" and "$145" in plain
    assert str(styles[str(cell["$157"])]["$633"]) == "$320"


@pytest.mark.unit
def test_a_header_paragraph_cell_is_bold(tmp_path):
    block = _table_block([["H"], ["a"]])
    block["table"]["rows"][0]["cells"][0] = _paragraph_cell(
        ["Head", "two"], header=True
    )
    top, styles = _storyline(tmp_path, [block])
    cell = _first_cells(top)[0]
    assert str(styles[str(cell["$157"])]["$13"]) == "$361"
    for child in cell["$146"]:
        assert str(styles[str(child["$157"])]["$13"]) == "$361"


@pytest.mark.unit
def test_a_link_into_a_paragraph_cell_lands_on_its_paragraph(tmp_path):
    from kfxgen.inline_style import make_link_flag

    block = _table_block([["a", "b"]])
    block["table"]["rows"][0]["cells"][0] = _paragraph_cell(
        ["first", "second"], keys={"second": "ch.xhtml#two"}
    )
    link = {
        "text": "see two",
        "spans": [(4, 3, frozenset({make_link_flag("ch.xhtml#two")}))],
    }
    gen = NativeKFXGenerator()
    out = tmp_path / "t.kfx"
    gen.generate_full_book(
        "T",
        "A",
        [{"title": "C", "text": "x", "blocks": [link, block]}],
        output_path=str(out),
    )
    frags = load_fragments(out)
    story = [f for f in frags if str(f.ftype) == "$259"][-1]
    by_eid = {e["$155"]: e for e in iter_entries(val(story)["$146"])}
    (target,) = [by_eid[t["$155"]] for t in _anchor_targets(frags).values()]
    content = {
        str(val(f)["name"]): list(val(f)["$146"])
        for f in frags
        if str(f.ftype) == "$145"
    }
    ref = target["$145"]
    assert str(content[str(ref["name"])][int(ref["$403"])]) == "second"


@pytest.mark.unit
def test_every_multi_column_table_carries_amazons_table_viewer_properties(tmp_path):
    # Without these the Voyage (5.13.6) and the Oasis (5.18.2.1.1) squeeze
    # columns until words break a character per line, even at 8 columns;
    # with them, tables up to 24 columns read correctly (#254). Without them
    # the Voyage also stacks the cells of a plain 2-3 column table (#272).
    top, _ = _storyline(
        tmp_path,
        [
            _table_block([["a1", "b1"]]),
            {"text": "Between.", "spans": []},
            _table_block([["c1", "d1", "e1"]]),
        ],
    )
    tables = [e for e in top if str(e["$159"]) == "$278"]
    assert len(tables) == 2
    for table in tables:
        assert [str(s) for s in table["$629"]] == ["$581", "$326"]
        assert str(table["$630"]) == "$632"


def _content_features(tmp_path, blocks):
    gen = NativeKFXGenerator()
    out = tmp_path / "t.kfx"
    gen.generate_full_book(
        "T", "A", [{"title": "C", "text": "x", "blocks": blocks}], output_path=str(out)
    )
    f585 = next(val(f) for f in load_fragments(out) if str(f.ftype) == "$585")
    return {str(e["$492"]): e["$589"]["version"]["$587"] for e in f585["$590"]}


@pytest.mark.unit
def test_a_book_with_a_zoom_table_declares_the_table_viewer(tmp_path):
    features = _content_features(tmp_path, [_table_block([["a", "b", "c", "d"]])])
    assert features.get("yj_table_viewer") == 1


@pytest.mark.unit
def test_a_book_without_a_table_does_not_declare_the_table_viewer(tmp_path):
    # Keeps books without tables byte-identical to 5.8.9.
    features = _content_features(tmp_path, [{"text": "Only text.", "spans": []}])
    assert "yj_table_viewer" not in features


@pytest.mark.unit
def test_790_goes_on_the_first_leaf_not_a_container(tmp_path):
    gen = NativeKFXGenerator()
    out = tmp_path / "t.kfx"
    gen.generate_full_book(
        "T",
        "A",
        [
            {
                "title": "Chapter",
                "text": "x",
                "_omit_title_heading": True,
                "blocks": [_table_block([["a"]])],
            }
        ],
        output_path=str(out),
    )
    story = [f for f in load_fragments(out) if str(f.ftype) == "$259"][-1]
    carriers = [e for e in iter_entries(val(story)["$146"]) if "$790" in e]
    assert len(carriers) == 1 and str(carriers[0]["$159"]) == "$269"


@pytest.mark.unit
def test_790_on_a_leading_paragraph_is_1(tmp_path):
    # A chapter opening with text: its first entry carries `$790` 1, as a
    # leading picture or rule does (#818, #825 review).
    out = tmp_path / "t.kfx"
    NativeKFXGenerator().generate_full_book(
        "T",
        "A",
        [
            {
                "title": "Chapter",
                "text": "x",
                "_omit_title_heading": True,
                "blocks": [_para("Body.")],
            }
        ],
        output_path=str(out),
    )
    story = [f for f in load_fragments(out) if str(f.ftype) == "$259"][-1]
    carriers = [e for e in iter_entries(val(story)["$146"]) if "$790" in e]
    assert [(str(e["$159"]), e["$790"]) for e in carriers] == [("$269", 1)]


@pytest.mark.parametrize("first", ["picture", "rule"])
@pytest.mark.unit
def test_790_goes_only_on_a_leading_picture_or_rule(tmp_path, first):
    # #282: the text after it gets none. An empty paragraph before a rule
    # keeps the rule at the edge until the empty block is dropped (#430 QA).
    from kfxgen.converter import _make_img_token
    from tests._helpers import jpeg_of

    if first == "picture":
        lead = [_para(_make_img_token("p.jpg", "", None))]
    else:
        lead = [_para(""), _rule()]
    out = tmp_path / "t.kfx"
    NativeKFXGenerator().generate_full_book(
        "T",
        "A",
        [
            {
                "title": "Chapter",
                "text": "x",
                "_omit_title_heading": True,
                "blocks": [*lead, _para("Body.")],
            }
        ],
        images={"p.jpg": jpeg_of(40, 30)},
        output_path=str(out),
    )
    story = [f for f in load_fragments(out) if str(f.ftype) == "$259"][-1]
    carriers = [e for e in iter_entries(val(story)["$146"]) if "$790" in e]
    assert [str(e["$159"]) for e in carriers] == [
        "$271" if first == "picture" else "$596"
    ]
    # Its value is 1, as on every other carrier (#818).
    assert [e["$790"] for e in carriers] == [1]


@pytest.mark.unit
def test_header_colspan_rowspan_reach_the_cell_style(tmp_path):
    block = _table_block([["H"], ["a"]])
    block["table"]["rows"][0]["group"] = "head"
    head = block["table"]["rows"][0]["cells"][0]
    head.update(header=True, colspan=2)
    block["table"]["rows"][1]["cells"][0]["rowspan"] = 2
    top, styles = _storyline(tmp_path, [block])
    table = next(e for e in top if str(e["$159"]) == "$278")
    head_group, body = table["$146"]
    assert (str(head_group["$159"]), str(body["$159"])) == ("$151", "$454")
    h = styles[str(head_group["$146"][0]["$146"][0]["$157"])]
    assert h["$148"] == 2 and str(h["$13"]) == "$361" and str(h["$34"]) == "$320"
    b = styles[str(body["$146"][0]["$146"][0]["$157"])]
    assert b["$149"] == 2 and "$148" not in b


def _cell_style_for_block_style(block_style):
    """Generate a book with embedded foo faces and one native table whose only
    cell has `block_style`; return that cell's $157 value (#219, #50)."""
    from kfxgen.font_table import Face, FontTable

    faces = [
        Face("foo", 400, False, b"\x00\x01\x00\x00r", "foo-400", "resource/font0"),
        Face("foo", 700, False, b"\x00\x01\x00\x00b", "foo-700", "resource/font1"),
        Face("foo", 400, True, b"\x00\x01\x00\x00i", "foo-400i", "resource/font2"),
    ]
    block = _table_block([["cell"]])
    block["table"]["rows"][0]["cells"][0]["block_style"] = block_style
    g = NativeKFXGenerator()
    g.generate_full_book(
        title="T",
        author="A",
        chapters=[{"title": "C1", "text": "x", "blocks": [block]}],
        font_table=FontTable(faces),
    )
    cells = [
        f.value
        for f in g.fragments
        if str(f.ftype) == "$157" and str(f.fid).endswith("_td")
    ]
    assert len(cells) == 1
    return cells[0]


@pytest.mark.unit
def test_css_bold_cell_style_declares_the_bold_face_weight():
    v = _cell_style_for_block_style({"font_family": ["foo"], "bold": True})
    assert v[IS("$13")] == IS("$361")
    assert v[IS("$11")] == "foo-700"


@pytest.mark.unit
def test_css_italic_cell_style_declares_the_italic_face_style():
    v = _cell_style_for_block_style({"font_family": ["foo"], "italic": True})
    assert v[IS("$12")] == IS("$382")
    assert v[IS("$11")] == "foo-400i"
    assert IS("$13") not in v


def _open_keys(chunks):
    return [
        (c.get("node"), c.get("anchor_keys")) for c in chunks if c["type"] == "open"
    ]


@pytest.mark.unit
def test_empty_row_is_skipped_and_its_keys_move_to_the_next_row():
    block = _table_block([["a"], [], ["b"]])
    block["table"]["rows"][1]["anchor_keys"] = ["k_empty"]
    block["table"]["rows"][2]["anchor_keys"] = ["k_next"]
    ch = _content([block])
    assert _open_keys(ch["all_chunks"]) == [
        ("table", []),
        ("body", None),
        ("row", []),
        ("row", ["k_empty", "k_next"]),
    ]
    last_row = [c for c in ch["all_chunks"] if c.get("node") == "row"][-1]
    assert last_row["anchor_offsets"] == {"k_empty": 0, "k_next": 0}


@pytest.mark.unit
def test_trailing_empty_row_keys_move_to_the_last_row():
    # Not the table: a `$278` is not a link target Amazon uses (I5). The last
    # row is nearest to where the row path put them, just after the table.
    block = _table_block([["a"], ["b"], []])
    block["table"]["rows"][2]["anchor_keys"] = ["k_last"]
    ch = _content([block])
    assert _open_keys(ch["all_chunks"]) == [
        ("table", []),
        ("body", None),
        ("row", []),
        ("row", ["k_last"]),
    ]
    last_row = [c for c in ch["all_chunks"] if c.get("node") == "row"][-1]
    assert last_row["anchor_offsets"] == {"k_last": 0}


def _anchor_targets(frags):
    return {
        str(val(f)["$180"]): val(f)["$183"] for f in frags if str(f.ftype) == "$266"
    }


@pytest.mark.unit
def test_link_into_a_cell_targets_the_cell_and_to_a_row_targets_the_row(tmp_path):
    from kfxgen.inline_style import make_link_flag

    block = _table_block([["a", "b"], ["c", "d"]])
    block["table"]["rows"][1]["anchor_keys"] = ["ch.xhtml#r2"]
    cell = block["table"]["rows"][0]["cells"][1]
    cell["anchor_keys"], cell["anchor_offsets"] = ["ch.xhtml#cb"], {"ch.xhtml#cb": 0}
    link = {
        "text": "see b and row 2",
        "spans": [
            (4, 1, frozenset({make_link_flag("ch.xhtml#cb")})),
            (10, 5, frozenset({make_link_flag("ch.xhtml#r2")})),
        ],
    }
    gen = NativeKFXGenerator()
    out = tmp_path / "t.kfx"
    gen.generate_full_book(
        "T",
        "A",
        [{"title": "C", "text": "x", "blocks": [link, block]}],
        output_path=str(out),
    )
    frags = load_fragments(out)
    story = [f for f in frags if str(f.ftype) == "$259"][-1]
    by_eid = {e["$155"]: e for e in iter_entries(val(story)["$146"])}
    targets = [by_eid[t["$155"]] for t in _anchor_targets(frags).values()]
    kinds = sorted(str(e["$159"]) for e in targets)
    assert kinds == ["$269", "$279"]


@pytest.mark.unit
@pytest.mark.parametrize("rowspan, expected", [(1, 1), (2, 3)])
def test_yj_table_version_follows_rowspan(tmp_path, rowspan, expected):
    block = _table_block([["a"], ["b"]])
    block["table"]["rows"][0]["cells"][0]["rowspan"] = rowspan
    gen = NativeKFXGenerator()
    out = tmp_path / "t.kfx"
    gen.generate_full_book(
        "T", "A", [{"title": "C", "text": "x", "blocks": [block]}], output_path=str(out)
    )
    f585 = next(val(f) for f in load_fragments(out) if str(f.ftype) == "$585")
    tables = [e for e in f585["$590"] if e["$492"] == "yj_table"]
    assert tables[0]["$589"]["version"]["$587"] == expected


@pytest.mark.unit
def test_block_keys_no_table_part_carries_go_on_the_last_row():
    # I1 backstop: a key on the table block that neither the table, a row
    # nor a cell declares must still land somewhere: the last emitted row.
    block = _table_block([["a"], ["b"]])
    block["anchor_keys"] = ["k_stray"]
    ch = _content([block])
    rows = [c for c in ch["all_chunks"] if c.get("node") == "row"]
    assert rows[-1]["anchor_keys"] == ["k_stray"]
    assert rows[-1]["anchor_offsets"] == {"k_stray": 0}


def _header_cell_span_style(tmp_path, flags, header=True):
    """Style of the one span in a cell holding "Name" with `flags` (#219)."""
    block = _table_block([["Name"], ["a"]])
    cell = block["table"]["rows"][0]["cells"][0]
    cell["header"] = header
    cell["spans"] = [(0, 4, frozenset(flags))]
    top, styles = _storyline(tmp_path, [block])
    table = next(e for e in top if str(e["$159"]) == "$278")
    cell_entry = next(
        e for e in iter_entries(table["$146"]) if str(e["$159"]) == "$269"
    )
    (span,) = cell_entry["$142"]
    return styles[str(span["$157"])]


@pytest.mark.unit
def test_an_italic_run_in_a_header_cell_stays_bold(tmp_path):
    # M1: the span style is the run's whole face. Without the header's bold
    # it said `$13 $350`, an explicit normal weight over the cell's bold.
    from kfxgen.inline_style import FLAG_ITALIC

    style = _header_cell_span_style(tmp_path, {FLAG_ITALIC})
    assert str(style["$13"]) == "$361"
    assert str(style["$12"]) == "$382"


@pytest.mark.unit
def test_a_superscript_run_in_a_header_cell_stays_bold(tmp_path):
    from kfxgen.inline_style import FLAG_SUPER

    style = _header_cell_span_style(tmp_path, {FLAG_SUPER})
    assert str(style["$13"]) == "$361"
    assert "$44" in style


@pytest.mark.unit
def test_an_italic_run_in_a_body_cell_is_not_bold(tmp_path):
    from kfxgen.inline_style import FLAG_ITALIC

    style = _header_cell_span_style(tmp_path, {FLAG_ITALIC}, header=False)
    assert str(style["$13"]) == "$350"


@pytest.mark.unit
def test_a_header_cell_set_to_normal_weight_is_not_bold(tmp_path):
    # `<th style="font-weight: normal">`, as Kindle Previewer 4.0.3 has it (#597).
    block = _table_block([["Head"], ["a"]])
    block["table"]["rows"][0]["cells"][0].update(header=True, not_bold=True)
    top, styles = _storyline(tmp_path, [block])
    cell = _first_cells(top)[0]
    assert str(styles[str(cell["$157"])].get("$13")) != "$361"


@pytest.mark.unit
def test_an_italic_run_in_a_normal_weight_header_cell_is_not_bold(tmp_path):
    from kfxgen.inline_style import FLAG_ITALIC

    block = _table_block([["Name"], ["a"]])
    cell = block["table"]["rows"][0]["cells"][0]
    cell.update(header=True, not_bold=True, spans=[(0, 4, frozenset({FLAG_ITALIC}))])
    top, styles = _storyline(tmp_path, [block])
    entry = _first_cells(top)[0]
    (span,) = entry["$142"]
    assert str(styles[str(span["$157"])]["$13"]) == "$350"


@pytest.mark.unit
def test_a_normal_weight_header_paragraph_cell_is_not_bold(tmp_path):
    block = _table_block([["H"], ["a"]])
    cell = _paragraph_cell(["Head", "two"], header=True)
    block["table"]["rows"][0]["cells"][0] = {**cell, "not_bold": True}
    top, styles = _storyline(tmp_path, [block])
    cell = _first_cells(top)[0]
    for entry in (cell, *cell["$146"]):
        assert str(styles[str(entry["$157"])].get("$13")) != "$361"


def _cell_styles_at_font_size(tmp_path, font_size):
    gen = NativeKFXGenerator()
    out = tmp_path / "t.kfx"
    chapter = {"title": "C", "text": "x", "blocks": [_table_block([["a"]])]}
    if font_size is not None:
        chapter["font_size"] = font_size
    gen.generate_full_book("T", "A", [chapter], output_path=str(out))
    return [
        val(f)
        for f in load_fragments(out)
        if str(f.ftype) == "$157" and str(f.fid).endswith("_td")
    ]


@pytest.mark.unit
def test_cell_style_carries_the_chapters_font_size(tmp_path):
    # M3: a table on a 0.75rem copyright page is set at that size too, as
    # its paragraphs are, written the way build_fragment_157 writes it.
    (style,) = _cell_styles_at_font_size(tmp_path, 0.75)
    assert float(style["$16"]["$307"]) == 0.75
    assert str(style["$16"]["$306"]) == "$505"


@pytest.mark.unit
@pytest.mark.parametrize("font_size", [None, 1.0])
def test_cell_style_omits_a_default_font_size(tmp_path, font_size):
    (style,) = _cell_styles_at_font_size(tmp_path, font_size)
    assert "$16" not in style


# --- a cell's vertical alignment (#269) --------------------------------------
#
# Kindle Previewer 4 writes $633 $58 for top, $60 for bottom and $320 for middle
# or nothing set, and no $633 for baseline, super, text-top or a length.


def _cell_styles(tmp_path, valigns, paragraphs=False):
    """One native row with a cell per entry of `valigns`; each cell's $157."""
    block = _table_block([[f"c{i}" for i in range(len(valigns))]])
    for cell, v in zip(block["table"]["rows"][0]["cells"], valigns):
        if v is not None:
            cell["valign"] = v
        if paragraphs:
            cell["paragraphs"] = [
                {"text": f"{cell['text']}a", "spans": [], "block_style": None},
                {"text": f"{cell['text']}b", "spans": [], "block_style": None},
            ]
    top, styles = _storyline(tmp_path, [block])
    table = next(e for e in top if str(e["$159"]) == "$278")
    (row,) = table["$146"][0]["$146"]
    return [styles[str(c["$157"])] for c in row["$146"]]


@pytest.mark.unit
@pytest.mark.parametrize(
    "valign, expected",
    [
        ("top", "$58"),
        ("bottom", "$60"),
        ("middle", "$320"),
        (None, "$320"),
        ("baseline", None),
        ("super", None),
        ("text-top", None),
        ("3px", None),
    ],
)
@pytest.mark.parametrize(
    "paragraphs", [False, True], ids=["text-cell", "paragraph-cell"]
)
def test_a_cells_vertical_align_reaches_its_style(
    tmp_path, valign, expected, paragraphs
):
    (style,) = _cell_styles(tmp_path, [valign], paragraphs=paragraphs)
    if expected is None:
        assert "$633" not in style
    else:
        assert str(style["$633"]) == expected
    # The rest of the cell style is unchanged: Previewer's padding stays.
    assert all(k in style for k in ("$52", "$53", "$54", "$55"))


@pytest.mark.unit
def test_middle_and_unset_cells_share_one_style(tmp_path):
    a, b, c = _cell_styles(tmp_path, ["middle", None, "top"])
    assert a is b or a == b
    assert len({str(s["$173"]) for s in (a, b, c)}) == 2


# --- which tables get the zoom button (#272) ---------------------------------
#
# Every table of 2 or more columns carries the table-viewer properties
# ($629/$630); a one-column table doesn't, and reads as plain paragraphs.
# Kindle Previewer 4.0.1 also leaves the viewer off plain 2-3 column tables,
# but the Voyage then stacks their cells (#272 device check), so those keep
# it. Every table keeps `max-width: 100%` ($65), as since 5.8.9.


def _shaped_table(rows):
    """rows: (group, [header flag per cell], colspan of the first cell)."""
    block = _table_block([["c"] * len(flags) for _, flags, _ in rows])
    for row, (group, flags, span) in zip(block["table"]["rows"], rows):
        row["group"] = group
        for cell, h in zip(row["cells"], flags):
            cell["header"] = h
        row["cells"][0]["colspan"] = span
    return block


def _zoom_and_max_width(tmp_path, block):
    top, styles = _storyline(tmp_path, [block])
    (table,) = [e for e in top if str(e["$159"]) == "$278"]
    style = styles[str(table["$157"])]
    return "$629" in table, "$630" in table, "$65" in style


B, H = False, True
_SHAPES = [
    ("one-column", [("body", [B], 1), ("body", [B], 1)], False),
    ("one-column-thead", [("head", [H], 1), ("body", [B], 1)], False),
    ("one-row-one-cell", [("body", [B], 1)], False),
    ("2x2-plain", [("body", [B, B], 1)] * 2, True),
    ("3x6-plain", [("body", [B, B, B], 1)] * 6, True),
    ("one-row-two-cells", [("body", [B, B], 1)], True),
    ("4-columns-plain", [("body", [B, B, B, B], 1)] * 2, True),
    ("2-columns-by-colspan", [("body", [B], 2), ("body", [B, B], 1)], True),
    ("2-columns-only-by-colspan", [("body", [B], 2), ("body", [B], 1)], True),
    ("thead", [("head", [B, B], 1), ("body", [B, B], 1)], True),
    ("row-headings-only", [("body", [H, B], 1), ("body", [H, B], 1)], True),
]


@pytest.mark.unit
@pytest.mark.parametrize(
    "rows, zoom", [s[1:] for s in _SHAPES], ids=[s[0] for s in _SHAPES]
)
def test_a_table_of_two_or_more_columns_gets_the_zoom_button(tmp_path, rows, zoom):
    has_629, has_630, has_max_width = _zoom_and_max_width(tmp_path, _shaped_table(rows))
    assert (has_629, has_630) == (zoom, zoom)
    assert has_max_width


def _declares_table_viewer(tmp_path, blocks):
    gen = NativeKFXGenerator()
    out = tmp_path / "t.kfx"
    gen.generate_full_book(
        "T", "A", [{"title": "C", "text": "x", "blocks": blocks}], output_path=str(out)
    )
    feats = [
        str(e["$492"])
        for f in load_fragments(out)
        if str(f.ftype) == "$585"
        for e in val(f)["$590"]
    ]
    return "yj_table_viewer" in feats


@pytest.mark.unit
def test_yj_table_viewer_is_declared_only_when_a_table_has_the_zoom_button(tmp_path):
    one_column = _shaped_table([("body", [B], 1)] * 2)
    two_columns = _shaped_table([("body", [B, B], 1)] * 2)
    assert _declares_table_viewer(tmp_path, [one_column]) is False
    assert _declares_table_viewer(tmp_path, [one_column, two_columns]) is True


# --- pictures in table cells (#262) ------------------------------------------
#
# Kindle Previewer 4.0.1 writes a cell's picture as a $271 entry inside the
# cell's $269 container, with no $157 style, so the picture shows at its own
# size within the cell; a caption is a text entry beside it.


def _png(w, h):
    import struct
    import zlib

    # Varied pixels, so even a small picture is over the 100 bytes below
    # which the generator skips an image as empty.
    raw = b"".join(
        b"\x00" + bytes((x * 7 + y * 13 + k) % 256 for x in range(w) for k in range(3))
        for y in range(h)
    )

    def chunk(t, d):
        return (
            struct.pack(">I", len(d))
            + t
            + d
            + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
        )

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def _pic(href="a.png"):
    return f"\x00IMG\x01{href}\x01x\x00"


def _para(text, anchor_keys=()):
    return {
        "text": text,
        "spans": [],
        "block_style": None,
        "anchor_keys": list(anchor_keys),
        "anchor_offsets": dict.fromkeys(anchor_keys, 0),
    }


@pytest.mark.unit
def test_a_picture_with_display_dims_is_sized_by_them_not_its_pixels(tmp_path):
    """An SVG drawn at twice its size is shown at its own size (#440): its
    width style and its `small` class come from the SVG's own size, while
    the resource states the PNG's real pixels."""
    out = tmp_path / "t.kfx"
    NativeKFXGenerator().generate_full_book(
        "T",
        "A",
        [
            {
                "title": "Chapter",
                "text": "x",
                "blocks": [_para(_pic(h)) for h in ("s.svg", "t.svg", "p.png")],
            }
        ],
        output_path=str(out),
        images={
            "s.svg": _png(400, 200),
            "t.svg": _png(128, 128),
            "p.png": _png(400, 200),
        },
        display_dims={"s.svg": (200, 100), "t.svg": (64, 64)},
    )
    frags = load_fragments(out)
    styles = {str(f.fid): val(f) for f in by_type(frags, "$157")}
    res = {str(f.fid): val(f) for f in by_type(frags, "$164")}
    shown = []
    for st in by_type(frags, "$259"):
        for e in iter_entries(val(st)["$146"]):
            if str(e.get("$159")) == "$271":
                r = res[str(e["$175"])]
                w = {str(k): v for k, v in styles[str(e["$157"])].items()}["$56"]
                shown.append(
                    (int(r["$422"]), int(r["$423"]), str(w["$307"]), str(w["$306"]))
                )
    assert shown == [
        (400, 200, "39.062", "$314"),  # 200 px wide of the 512 px column
        (128, 128, "12.5", "$314"),  # 64 px wide: by width too (#462)
        (400, 200, "78.125", "$314"),  # no display size: its pixels decide
    ]


def _picture_table(paragraphs):
    block = _table_block([["p", "side"]])
    block["table"]["rows"][0]["cells"][0]["paragraphs"] = paragraphs
    return block


def _picture_book(tmp_path, blocks):
    gen = NativeKFXGenerator()
    out = tmp_path / "t.kfx"
    gen.generate_full_book(
        "T",
        "A",
        [{"title": "Chapter", "text": "x", "blocks": blocks}],
        output_path=str(out),
        images={"a.png": _png(400, 300), "b.png": _png(15, 15)},
    )
    frags = load_fragments(out)
    story = [f for f in frags if str(f.ftype) == "$259"][-1]
    content = {
        str(val(f)["name"]): list(val(f)["$146"]) for f in by_type(frags, "$145")
    }
    table = next(e for e in val(story)["$146"] if str(e["$159"]) == "$278")
    cell = table["$146"][0]["$146"][0]["$146"][0]

    def shape(e):
        if str(e["$159"]) == "$271":
            return ("picture", "$157" in e, "$175" in e)
        if not e.get("$145"):
            # A mixed entry: its words and pictures (#565).
            return (
                "mixed",
                [k if isinstance(k, str) else "picture" for k in e["$146"]],
            )
        ref = e["$145"]
        return ("text", str(content[str(ref["name"])][int(ref["$403"])]))

    return frags, cell, [shape(e) for e in cell["$146"]]


@pytest.mark.unit
def test_a_picture_only_cell_is_a_container_of_one_unstyled_picture(tmp_path):
    _, cell, shapes = _picture_book(tmp_path, [_picture_table([_para(_pic())])])
    assert str(cell["$159"]) == "$269"
    assert shapes == [("picture", False, True)]


@pytest.mark.unit
@pytest.mark.parametrize(
    "paragraphs, expected",
    [
        (
            [_para(_pic()), _para("Captain Smith")],
            [("picture", False, True), ("text", "Captain Smith")],
        ),
        (
            [_para("Captain Smith"), _para(_pic())],
            [("text", "Captain Smith"), ("picture", False, True)],
        ),
        # Two side by side: one paragraph holding both, as Kindle Previewer
        # 4.0.3 writes them in a cell too (#762, probe PSS2 P13, P14).
        (
            [_para(f"{_pic()}{_pic('b.png')}")],
            [("mixed", ["picture", "picture"])],
        ),
        # Inside the words: one entry, as Kindle Previewer 4.0.3 writes it
        # in a cell (#565; #262 cut it into three).
        (
            [_para(f"Press {_pic('b.png')} to stop.")],
            [("mixed", ["Press ", "picture", " to stop."])],
        ),
        # A cell of words and pictures is one paragraph since #565: a
        # picture alone on its line is still an entry of its own.
        (
            [_para(f"{_pic()}\nCaptain Smith")],
            [("picture", False, True), ("text", "Captain Smith")],
        ),
    ],
    ids=[
        "caption-below",
        "caption-above",
        "two-pictures",
        "inside-a-line",
        "own-line-one-paragraph",
    ],
)
def test_a_cells_pictures_and_text_are_entries_in_order(tmp_path, paragraphs, expected):
    _, _, shapes = _picture_book(tmp_path, [_picture_table(paragraphs)])
    assert shapes == expected


def _float_pic(href="a.png"):
    return f"\x00IMG\x01{href}\x01x\x01\x01left\x00"


@pytest.mark.unit
@pytest.mark.parametrize(
    "paragraphs, expected",
    [
        (
            [_para(f"{_float_pic()}C1 words in a cell.")],
            [("picture", False, True), ("text", "C1 words in a cell.")],
        ),
        (
            [_para(f"C2 words {_float_pic()} more.")],
            [("mixed", ["C2 words ", "picture", "more."])],
        ),
    ],
    ids=["lead", "middle"],
)
def test_a_cells_floated_pictures_are_not_wrapped(tmp_path, paragraphs, expected):
    """Previewer writes no container round a cell's paragraph (QA on #697),
    and floats nothing in a cell (#699): a float first is a picture entry, one
    among the words stays in them unfloated, the space after it dropped."""
    _, _, shapes = _picture_book(tmp_path, [_picture_table(paragraphs)])
    assert shapes == expected


@pytest.mark.unit
def test_a_box_in_a_cell_keeps_its_floats_unwrapped(tmp_path):
    """A bordered box in a cell: its paragraphs aren't wrapped either (QA on
    #697)."""
    box = _box_block([_para(f"{_float_pic()}B1 words in a boxed cell.")])
    _, cell, _ = _picture_book(tmp_path, [_picture_table([box])])
    (inner,) = [e for e in cell["$146"] if str(e["$159"]) == "$270"]
    assert [str(k["$159"]) for k in inner["$146"]] == ["$271", "$269"]


def _sized_pic(size, href="a.png"):
    return f"\x00IMG\x01{href}\x01x\x01{size}\x00"


@pytest.mark.unit
@pytest.mark.parametrize(
    "size, expected",
    [
        ("w=40", {"$56": "100$314", "$65": "18$318"}),
        ("w=120px", {"$56": "100$314", "$65": "54$318"}),
        ("w=2em", {"$56": "100$314", "$65": "2$308"}),
        ("w=50%", {"$56": "50$314", "$65": "50$314"}),
        ("h=50%", {"$57": "50$314"}),
        ("h=3em", {"$56": "100$314", "$65": "4$308"}),
    ],
    ids=["attribute", "px", "em", "percent", "percent-height", "em-height"],
)
def test_a_sized_picture_alone_in_a_cell_keeps_its_size(tmp_path, size, expected):
    """Kindle Previewer 4.0.3 caps a cell's picture at the markup's width in
    `$65` (px at 0.45pt) and gives `$56` a share of the cell from its own
    layout; kfxgen writes 100%, the same width while the cell is as wide.
    A % width is both, a % height `$57`, a height alone its shape's width
    (a.png is 400 x 300: 3em high is 4em wide) (#698)."""
    frags, cell, _ = _picture_book(
        tmp_path, [_picture_table([_para(_sized_pic(size))])]
    )
    styles = {str(f.fid): val(f) for f in by_type(frags, "$157")}
    (picture,) = cell["$146"]
    style = styles[str(picture["$157"])]
    got = {
        str(k): f"{v['$307']}{v['$306']}"
        for k, v in style.items()
        if str(k) in ("$56", "$57", "$65")
    }
    assert got == expected
    assert str(style["$546"]) == "$377"


@pytest.mark.unit
def test_the_words_after_a_cells_lead_float_take_no_space(tmp_path):
    """Previewer writes the words straight after the picture (QA on #701:
    without `tight` they got kfxgen's line above)."""
    frags, cell, _ = _picture_book(
        tmp_path, [_picture_table([_para(f"{_float_pic()}C9 words after.")])]
    )
    styles = {str(f.fid): val(f) for f in by_type(frags, "$157")}
    (text,) = [e for e in cell["$146"] if e.get("$145")]
    assert "$47" not in {str(k) for k in styles[str(text["$157"])]}


@pytest.mark.unit
def test_a_box_in_a_box_in_a_cell_keeps_its_floats_unwrapped(tmp_path):
    """The cell's mark reaches boxes within boxes (#700)."""
    inner = _box_block([_para(f"{_float_pic()}B2 words in nested boxes.")])
    _, cell, _ = _picture_book(tmp_path, [_picture_table([_box_block([inner])])])
    (outer,) = [e for e in cell["$146"] if str(e["$159"]) == "$270"]
    (box,) = [e for e in outer["$146"] if str(e["$159"]) == "$270"]
    assert [str(k["$159"]) for k in box["$146"]] == ["$271", "$269"]


@pytest.mark.unit
def test_pictures_only_in_cells_allocate_no_picture_width_style(tmp_path):
    # A cell's picture has no style; allocating the width style the body
    # flow uses would leave an unreferenced $157, which upstream grades an
    # error (#102).
    frags, _, _ = _picture_book(tmp_path, [_picture_table([_para(_pic())])])
    assert not [f for f in by_type(frags, "$157") if str(f.fid).startswith("s_img")]


@pytest.mark.unit
def test_a_link_to_a_picture_in_a_cell_lands(tmp_path):
    from kfxgen.inline_style import make_link_flag

    gen = NativeKFXGenerator()
    link = {
        "text": "See",
        "spans": [(0, 3, frozenset({make_link_flag("c.xhtml#fig")}))],
        "anchor_keys": [],
    }
    gen.generate_full_book(
        "T",
        "A",
        [
            {
                "title": "C",
                "text": "x",
                "blocks": [link, _picture_table([_para(_pic(), ["c.xhtml#fig"])])],
            }
        ],
        output_path=str(tmp_path / "o.kfx"),
        images={"a.png": _png(400, 300)},
    )
    assert _collect_link_targets(gen), "the link to the picture was dropped"


@pytest.mark.unit
def test_a_cell_whose_only_picture_is_missing_keeps_an_empty_entry(tmp_path):
    # A picture the book doesn't hold is dropped, as in the body; the cell
    # keeps an empty text entry, as an empty text cell does, rather than
    # becoming an empty container.
    _, _, shapes = _picture_book(tmp_path, [_picture_table([_para(_pic("gone.png"))])])
    assert shapes == [("text", " ")]


def _link_lands(tmp_path, target_block):
    from kfxgen.inline_style import make_link_flag

    gen = NativeKFXGenerator()
    link = {
        "text": "See",
        "spans": [(0, 3, frozenset({make_link_flag("c.xhtml#fig")}))],
        "anchor_keys": [],
    }
    gen.generate_full_book(
        "T",
        "A",
        [{"title": "C", "text": "x", "blocks": [link, target_block]}],
        output_path=str(tmp_path / "o.kfx"),
        images={"a.png": _png(400, 300)},
    )
    return bool(_collect_link_targets(gen))


@pytest.mark.unit
def test_a_link_to_a_missing_picture_in_a_cell_still_lands(tmp_path):
    # #290 review: a picture the book doesn't hold (or one of 100 bytes or
    # less, which the generator skips) emitted nothing, so its id was lost
    # and the link to it became plain text. On main it landed on the row.
    table = _picture_table([_para(_pic("gone.png"), ["c.xhtml#fig"])])
    assert _link_lands(tmp_path, table)


@pytest.mark.unit
def test_a_link_to_a_missing_picture_in_a_cell_with_text_still_lands(tmp_path):
    table = _picture_table([_para(_pic("gone.png"), ["c.xhtml#fig"]), _para("Caption")])
    assert _link_lands(tmp_path, table)


# --- table and cell borders (#264) -------------------------------------------
#
# Kindle Previewer 4.0.1: equal sides as border-width $93, border-style $88
# and, unless black, border-color $83 (ARGB); one side as its own width
# ($94-$97), style ($89-$92) and colour ($84-$87). A table's default grey $83
# goes when its CSS border is black, as Previewer writes it.

_SIDES4 = ("top", "right", "bottom", "left")


def _bordered_styles(tmp_path, table_border=None, cell_border=None):
    block = _table_block([["a", "b"], ["c", "d"]])
    block["table"]["border"] = table_border
    for r in block["table"]["rows"]:
        for c in r["cells"]:
            c["border"] = cell_border
    top, styles = _storyline(tmp_path, [block])
    table = next(e for e in top if str(e["$159"]) == "$278")
    cell = table["$146"][0]["$146"][0]["$146"][0]

    def flat(st):
        out = {}
        for k, v in st.items():
            k = str(k)
            if k in ("$173", "$52", "$53", "$54", "$55", "$633"):
                continue
            if hasattr(v, "get") and "$307" in {str(x) for x in v}:
                v = f"{float(v['$307']):g}{ {'$318': 'pt'}.get(str(v['$306']), str(v['$306'])) }"
            out[k] = str(v)
        return out

    return flat(styles[str(table["$157"])]), flat(styles[str(cell["$157"])])


def _sides(kind, width, colour):
    return dict.fromkeys(_SIDES4, (kind, width, colour))


@pytest.mark.unit
def test_a_borderless_table_is_unchanged(tmp_path):
    table, cell = _bordered_styles(tmp_path)
    assert table == {
        "$16": "1$505",
        "$65": "100$314",
        "$42": "1$310",
        "$83": "4286611584",
    }
    assert cell == {}


@pytest.mark.unit
def test_a_css_black_table_border_writes_width_and_style_and_drops_the_grey(tmp_path):
    table, _ = _bordered_styles(tmp_path, table_border=_sides("solid", 0.45, None))
    assert table["$93"] == "0.45pt" and table["$88"] == "$328"
    assert "$83" not in table


@pytest.mark.unit
def test_the_border_attribute_frame_keeps_the_grey(tmp_path):
    table, cell = _bordered_styles(
        tmp_path,
        table_border=_sides("outset", 1.35, 0xFF808080),
        cell_border=_sides("inset", 0.45, None),
    )
    assert (table["$93"], table["$88"], table["$83"]) == (
        "1.35pt",
        "$337",
        "4286611584",
    )
    assert (cell["$93"], cell["$88"]) == ("0.45pt", "$336") and "$83" not in cell


@pytest.mark.unit
def test_a_coloured_cell_border_writes_its_colour(tmp_path):
    _, cell = _bordered_styles(tmp_path, cell_border=_sides("dotted", 0.9, 0xFFFF0000))
    assert cell == {"$93": "0.9pt", "$88": "$331", "$83": str(0xFFFF0000)}


@pytest.mark.unit
def test_one_side_writes_that_sides_properties(tmp_path):
    _, cell = _bordered_styles(
        tmp_path, cell_border={"bottom": ("solid", 0.45, 0xFF336699)}
    )
    assert cell == {"$96": "0.45pt", "$91": "$328", "$86": str(0xFF336699)}


@pytest.mark.unit
def test_cells_with_different_borders_get_different_styles(tmp_path):
    block = _table_block([["a", "b"]])
    block["table"]["rows"][0]["cells"][0]["border"] = _sides("solid", 0.45, None)
    top, styles = _storyline(tmp_path, [block])
    table = next(e for e in top if str(e["$159"]) == "$278")
    a, b = table["$146"][0]["$146"][0]["$146"]
    assert str(a["$157"]) != str(b["$157"])
    assert "$93" not in styles[str(b["$157"])]


# --- column widths (#264) ----------------------------------------------------
#
# Kindle Previewer 4.0.1 writes a table's column widths as $152 on the $278:
# one entry per <col>, {$56: n%, $546: $377} or {} for a column with none;
# from cell widths, {$56: n%} with adjacent equal widths merged by a $118
# count. Trailing empty entries are left out. A cell that sets its own width
# gets $546 $377 in its style.


def _widths_table(tmp_path, column_widths, width_set=()):
    block = _table_block([["a", "b", "c"], ["d", "e", "f"]])
    block["table"]["column_widths"] = column_widths
    for i in width_set:
        block["table"]["rows"][0]["cells"][i]["width_set"] = True
    top, styles = _storyline(tmp_path, [block])
    table = next(e for e in top if str(e["$159"]) == "$278")

    def entry(e):
        out = {}
        for k, v in e.items():
            if hasattr(v, "get"):
                v = f"{float(v['$307']):g}{str(v['$306'])}"
            out[str(k)] = str(v)
        return out

    widths = [entry(e) for e in table["$152"]] if "$152" in table else None
    cells = table["$146"][0]["$146"][0]["$146"]
    box = ["$546" in styles[str(c["$157"])] for c in cells]
    return widths, box


@pytest.mark.unit
@pytest.mark.parametrize(
    "column_widths, expected",
    [
        (None, None),
        (
            ("col", [20.0, 30.0, 50.0]),
            [
                {"$56": "20$314", "$546": "$377"},
                {"$56": "30$314", "$546": "$377"},
                {"$56": "50$314", "$546": "$377"},
            ],
        ),
        (
            ("col", [20.0, None, 50.0]),
            [{"$56": "20$314", "$546": "$377"}, {}, {"$56": "50$314", "$546": "$377"}],
        ),
        (("col", [20.0, None, None]), [{"$56": "20$314", "$546": "$377"}]),
        (("cell", [None, 40.0, None]), [{}, {"$56": "40$314"}]),
        (
            ("cell", [25.0, 25.0, 50.0]),
            [{"$56": "25$314", "$118": "2"}, {"$56": "50$314"}],
        ),
        (("cell", [33.5, 33.5, 33.5]), [{"$56": "33.5$314", "$118": "3"}]),
    ],
    ids=[
        "none",
        "col",
        "col-gap",
        "col-trailing-empty",
        "cell-second",
        "cell-merged",
        "cell-all-equal",
    ],
)
def test_column_widths_are_written_as_previewer_writes_them(
    tmp_path, column_widths, expected
):
    assert _widths_table(tmp_path, column_widths)[0] == expected


@pytest.mark.unit
def test_a_cell_that_sets_a_width_gets_border_box_sizing(tmp_path):
    _, box = _widths_table(tmp_path, ("cell", [None, 40.0, None]), width_set=[1])
    assert box == [False, True, False]


@pytest.mark.unit
@pytest.mark.parametrize(
    "width, expected",
    [
        (None, {}),
        (100.0, {"$56": "100$314", "$63": "100$314", "$546": "$377"}),
        (80.0, {"$63": "80$314", "$546": "$377"}),
    ],
    ids=["none", "100", "80"],
)
def test_a_percentage_table_width_is_written_as_previewer_writes_it(
    tmp_path, width, expected
):
    block = _table_block([["a", "b"]])
    block["table"]["width"] = width
    top, styles = _storyline(tmp_path, [block])
    table = next(e for e in top if str(e["$159"]) == "$278")
    st = styles[str(table["$157"])]
    got = {
        str(k): f"{float(v['$307']):g}{str(v['$306'])}" if hasattr(v, "get") else str(v)
        for k, v in st.items()
        if str(k) in ("$56", "$63", "$546")
    }
    assert got == expected


# --- cell padding and row borders (#264) -------------------------------------
#
# Kindle Previewer 4.0.1: top/bottom padding em / 1.2 lh, left/right
# em x 3.125 % (over the table's width fraction), a percentage p as
# p x 32 / 100 em vertically and p % horizontally, a zero side left out.
# Under border-collapse a row's or group's border goes on its own $157.


def _padded_cell(tmp_path, padding, table_width=None):
    block = _table_block([["a", "b"]])
    block["table"]["rows"][0]["cells"][0]["padding"] = padding
    block["table"]["width"] = table_width
    top, styles = _storyline(tmp_path, [block])
    table = next(e for e in top if str(e["$159"]) == "$278")
    cell = table["$146"][0]["$146"][0]["$146"][0]
    return {
        str(k): f"{v['$307']}{str(v['$306'])}"
        for k, v in styles[str(cell["$157"])].items()
        if str(k) in ("$52", "$53", "$54", "$55")
    }


_SIDES = ("top", "right", "bottom", "left")


@pytest.mark.unit
@pytest.mark.parametrize(
    "padding, table_width, expected",
    [
        (
            None,
            None,
            {
                "$52": "0.03125$310",
                "$53": "0.117$314",
                "$54": "0.03125$310",
                "$55": "0.117$314",
            },
        ),
        (
            dict.fromkeys(_SIDES, 1.0),
            None,
            {
                "$52": "0.833333$310",
                "$53": "3.125$314",
                "$54": "0.833333$310",
                "$55": "3.125$314",
            },
        ),
        (
            dict.fromkeys(_SIDES, 0.375),
            None,
            {
                "$52": "0.3125$310",
                "$53": "1.172$314",
                "$54": "0.3125$310",
                "$55": "1.172$314",
            },
        ),
        (
            dict.fromkeys(_SIDES, 0.5),
            None,
            {
                "$52": "0.416667$310",
                "$53": "1.563$314",
                "$54": "0.416667$310",
                "$55": "1.563$314",
            },
        ),
        (
            dict.fromkeys(_SIDES, 0.375),
            80.0,
            {
                "$52": "0.3125$310",
                "$53": "1.465$314",
                "$54": "0.3125$310",
                "$55": "1.465$314",
            },
        ),
        (
            dict.fromkeys(_SIDES, ("%", 5.0)),
            None,
            {
                "$52": "1.33333$310",
                "$53": "5$314",
                "$54": "1.33333$310",
                "$55": "5$314",
            },
        ),
        (dict.fromkeys(_SIDES, 0.0), None, {}),
        (
            {"top": 0.0375, "right": 0.0375, "bottom": 0.0375, "left": 1.0},
            None,
            {
                "$52": "0.03125$310",
                "$53": "3.125$314",
                "$54": "0.03125$310",
                "$55": "0.117$314",
            },
        ),
    ],
    ids=[
        "default",
        "1em",
        "10px",
        "6pt",
        "10px-80pc-table",
        "5pc",
        "zero",
        "left-only",
    ],
)
def test_cell_padding_is_written_as_previewer_writes_it(
    tmp_path, padding, table_width, expected
):
    assert _padded_cell(tmp_path, padding, table_width) == expected


@pytest.mark.unit
def test_a_row_and_a_group_border_get_their_own_style(tmp_path):
    block = _table_block([["a", "b"], ["c", "d"]])
    block["table"]["rows"][0]["border"] = {"bottom": ("solid", 0.45, None)}
    for r in block["table"]["rows"]:
        r["group_border"] = {"top": ("solid", 0.9, None)}
    top, styles = _storyline(tmp_path, [block])
    table = next(e for e in top if str(e["$159"]) == "$278")
    group = table["$146"][0]
    rows = group["$146"]

    def border(e):
        if "$157" not in e:
            return None
        return {
            str(k): f"{float(v['$307']):g}" if hasattr(v, "get") else str(v)
            for k, v in styles[str(e["$157"])].items()
            if str(k) != "$173"
        }

    assert border(group) == {"$94": "0.9", "$89": "$328"}
    assert border(rows[0]) == {"$96": "0.45", "$91": "$328"}
    assert border(rows[1]) is None


# --- run styles inside table cells (#281) ------------------------------------
#
# A run's style is a whole paragraph style plus its emphasis, so it carried the
# default text-align: justify. In body text that matches the paragraph; in a
# cell KFX Input flags it as an ineffective span property. Runs in cells now
# carry no $34; body runs are unchanged.


def _run_styles(tmp_path, blocks):
    top, styles = _storyline(tmp_path, blocks)
    out = []
    for e in iter_entries(top):
        for sp in e.get("$142") or []:
            if "$157" in sp:
                out.append(("$34" in styles[str(sp["$157"])], str(e["$159"])))
    return out


@pytest.mark.unit
def test_a_run_in_a_table_cell_carries_no_text_align(tmp_path):
    from kfxgen.inline_style import FLAG_ITALIC

    block = _table_block([["a x", "b"]])
    block["table"]["rows"][0]["cells"][0]["spans"] = [(2, 1, frozenset({FLAG_ITALIC}))]
    assert _run_styles(tmp_path, [block]) == [(False, "$269")]


@pytest.mark.unit
def test_a_run_in_a_paragraph_cell_carries_no_text_align(tmp_path):
    from kfxgen.inline_style import FLAG_BOLD

    block = _table_block([["p", "b"]])
    block["table"]["rows"][0]["cells"][0]["paragraphs"] = [
        {
            "text": "one x",
            "spans": [(4, 1, frozenset({FLAG_BOLD}))],
            "block_style": None,
        },
        {"text": "two", "spans": [], "block_style": None},
    ]
    assert _run_styles(tmp_path, [block]) == [(False, "$269")]


@pytest.mark.unit
def test_a_run_in_body_text_keeps_its_text_align(tmp_path):
    from kfxgen.inline_style import FLAG_ITALIC

    para = {
        "text": "a x",
        "spans": [(2, 1, frozenset({FLAG_ITALIC}))],
        "anchor_keys": [],
    }
    assert _run_styles(tmp_path, [para]) == [(True, "$269")]


# --- no unreferenced styles (#281) -------------------------------------------
#
# The chapter's default paragraph style was written whether or not anything
# used it: a chapter of nothing but tables, or (pg2701 since #286) one whose
# only plain paragraphs were removed, left it unreferenced, which KFX Input
# grades an error.


def _unreferenced_styles(tmp_path, blocks):
    out = tmp_path / "t.kfx"
    NativeKFXGenerator().generate_full_book(
        "T",
        "A",
        [{"title": "Chapter", "text": "x", "blocks": blocks}],
        output_path=str(out),
    )
    frags = load_fragments(out)
    referenced = set()
    for story in by_type(frags, "$259"):
        for e in iter_entries(val(story)["$146"]):
            if "$157" in e:
                referenced.add(str(e["$157"]))
            for sp in e.get("$142") or []:
                if "$157" in sp:
                    referenced.add(str(sp["$157"]))
    return {str(f.fid) for f in by_type(frags, "$157")} - referenced


@pytest.mark.unit
def test_a_tables_only_chapter_writes_no_unreferenced_style(tmp_path):
    assert (
        _unreferenced_styles(tmp_path, [_table_block([["a", "b"], ["c", "d"]])])
        == set()
    )


@pytest.mark.unit
def test_an_ordinary_chapter_still_writes_its_paragraph_style(tmp_path):
    assert (
        _unreferenced_styles(tmp_path, [{"text": "Plain text.", "spans": []}]) == set()
    )


# --- a body paragraph holding only a missing picture (#291) -----------------
#
# A picture the book doesn't hold (or one of 100 bytes or less, which the
# generator skips) emits nothing, so its paragraph's ids were dropped and a
# link to one became plain text. They now go on the next block's first entry
# (a table's first row), else the chapter's last entry, else its placeholder.

_GONE = "\x00IMG\x01gone.png\x01x\x00"


def _keys_by_chunk(blocks):
    gen = NativeKFXGenerator()
    gen._resolved_image_refs = None
    chunks = gen._build_chapter_content(
        [{"title": "Chapter", "text": "x", "blocks": blocks}]
    )["all_chunks"]
    return [
        (c.get("type"), c.get("node"), c.get("text"), tuple(c.get("anchor_keys") or ()))
        for c in chunks
        if c.get("anchor_keys")
    ]


def _gone(key="c.xhtml#fig"):
    return {
        "text": _GONE,
        "spans": [],
        "anchor_keys": [key],
        "anchor_offsets": {key: 0},
    }


@pytest.mark.unit
def test_a_missing_pictures_id_goes_on_the_next_paragraph():
    keys = _keys_by_chunk(
        [{"text": "Before.", "spans": []}, _gone(), {"text": "After.", "spans": []}]
    )
    assert ("text", None, "After.", ("c.xhtml#fig",)) in keys


@pytest.mark.unit
def test_a_missing_pictures_id_at_the_chapters_end_goes_on_the_last_entry():
    keys = _keys_by_chunk([{"text": "Before.", "spans": []}, _gone()])
    assert ("text", None, "Before.", ("c.xhtml#fig",)) in keys


@pytest.mark.unit
def test_a_missing_pictures_id_before_a_table_goes_on_its_first_row():
    keys = _keys_by_chunk([_gone(), _table_block([["a", "b"]])])
    assert ("open", "row", None, ("c.xhtml#fig",)) in keys


@pytest.mark.unit
def test_a_chapter_of_only_a_missing_picture_keeps_its_id():
    keys = _keys_by_chunk([_gone()])
    assert [k[3] for k in keys] == [("c.xhtml#fig",)]


@pytest.mark.unit
def test_a_link_to_a_missing_picture_in_the_body_lands(tmp_path):
    # The case #290's review found; on main it was plain text.
    from kfxgen.inline_style import make_link_flag

    gen = NativeKFXGenerator()
    link = {
        "text": "See",
        "spans": [(0, 3, frozenset({make_link_flag("c.xhtml#fig")}))],
        "anchor_keys": [],
    }
    gen.generate_full_book(
        "T",
        "A",
        [
            {
                "title": "C",
                "text": "x",
                "blocks": [link, _gone(), {"text": "After.", "spans": []}],
            }
        ],
        output_path=str(tmp_path / "o.kfx"),
    )
    assert _collect_link_targets(gen), "the link to the missing picture was dropped"


@pytest.mark.unit
def test_a_missing_pictures_id_with_no_other_entry_lands_on_the_placeholder():
    # A chapter with no title heading and nothing but the missing picture:
    # the id goes on the placeholder entry every chapter keeps.
    gen = NativeKFXGenerator()
    gen._resolved_image_refs = None
    chunks = gen._build_chapter_content(
        [
            {"title": "One", "text": "x", "blocks": [{"text": "Text.", "spans": []}]},
            {
                "title": "Two",
                "text": "x",
                "blocks": [_gone()],
                "_omit_title_heading": True,
            },
        ]
    )
    start, end = chunks["chapter_chunk_ranges"][1]
    second = chunks["all_chunks"][start:end]
    # The placeholder is a blank entry (a no-break space).
    assert [
        ((c.get("text") or "").strip(), tuple(c.get("anchor_keys") or ()))
        for c in second
    ] == [("", ("c.xhtml#fig",))]


# ── #277: cutting the chapter title shifts the paragraph's anchors too ───────


@pytest.mark.unit
def test_anchor_in_a_heading_opening_with_the_title_lands_on_it(tmp_path):
    """A heading that opens with the chapter title prints whole (#481), and a
    return link to a marker in it lands on the marker (#491)."""
    body = "Chapter One. It was a long day and the road went on and on1 until night."
    offset = body.index("1 until")
    chapters = _round_trip_chapters(body, offset)
    chapters[0]["blocks"][0]["heading"] = True
    gen = NativeKFXGenerator()
    gen.generate_full_book(
        title="T",
        author="A",
        chapters=chapters,
        output_path=str(tmp_path / "o.kfx"),
    )
    # The note's anchor sits at its paragraph's start; the marker's keeps
    # its offset in the heading that prints its block (#491).
    found = dict(_anchor_named_by_return_link(gen))
    assert len(found) == 2
    assert {off for _pos, off in found.values()} == {None, offset}


@pytest.mark.unit
def test_an_anchor_past_its_paragraphs_end_still_lands(tmp_path):
    """An offset that no piece of the paragraph holds goes on the paragraph's
    first piece, so the return link lands there instead of going dead."""
    body = "Prose with a marker.X"
    chapters = _round_trip_chapters(body, len(body) - 1)
    chapters[0]["blocks"][0]["anchor_offsets"] = {"chapter_001.xhtml#ref1": 500}
    gen = NativeKFXGenerator()
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    # Both ends resolve: the note's anchor and the marker's.
    found = dict(_anchor_named_by_return_link(gen))
    assert len(found) == 2


@pytest.mark.unit
def test_trim_text_clamps_anchor_offsets_to_the_text_left():
    """An anchor inside the cut goes to the start, not a negative offset;
    one past the end goes to the end."""
    from kfxgen.native_generator import _trim_text

    part = {"text": "Chapter One. Text", "anchor_offsets": {"in": 4, "past": 99}}
    assert _trim_text(part, 11)["anchor_offsets"] == {"in": 0, "past": 6}


@pytest.mark.unit
def test_an_anchor_inside_the_title_heading_keeps_its_offset(tmp_path):
    body = "Chapter One. It was a long day.X"
    chapters = _round_trip_chapters(body, len(body) - 1)
    # A heading: a paragraph that runs the title in is printed whole (#468).
    chapters[0]["blocks"][0]["heading"] = True
    # `<p>Chapter <a id="ref1"/>One. ...`: the id sits inside the title.
    chapters[0]["blocks"][0]["anchor_offsets"] = {"chapter_001.xhtml#ref1": 8}
    gen = NativeKFXGenerator()
    gen.generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(tmp_path / "o.kfx")
    )
    # The heading prints the block's text, so the id stays at "One" (#491).
    found = dict(_anchor_named_by_return_link(gen))
    assert {off for _pos, off in found.values()} == {None, 8}


# ── #238 stage 2: a box is a `$270` around its paragraphs ────────────────────


def _box_block(kids, **box):
    style = {
        "border": {
            s: ("solid", 0.45, None) for s in ("top", "right", "bottom", "left")
        },
        "background": 0xFFEEEEEE,
        "padding": dict.fromkeys(("top", "right", "bottom", "left"), 0.5),
        "margin_left": 6.25,
        "margin_right": 6.25,
    }
    style.update(box)
    return {
        "type": "box",
        "text": "\n\n".join(k["text"] for k in kids),
        "spans": [],
        "blocks": kids,
        "anchor_keys": [],
        "box": style,
    }


def _para(text, keys=()):
    return {
        "text": text,
        "spans": [],
        "anchor_keys": list(keys),
        "anchor_offsets": dict.fromkeys(keys, 0),
    }


def _book(tmp_path, chapters):
    from tests._kfx_introspect import by_type, iter_entries, load_fragments, val

    out = tmp_path / "b.kfx"
    NativeKFXGenerator().generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(out)
    )
    frags = load_fragments(out)
    content = {
        str(val(f)["name"]): list(val(f)["$146"]) for f in by_type(frags, "$145")
    }
    styles = {str(f.fid): val(f) for f in by_type(frags, "$157")}
    entries = [
        e for st in by_type(frags, "$259") for e in iter_entries(val(st)["$146"])
    ]

    def text(e):
        r = e.get("$145")
        return str(content[str(r["name"])][int(r["$403"])]) if r else None

    anchors = {str(f.fid): val(f)["$183"]["$155"] for f in by_type(frags, "$266")}
    return entries, styles, text, anchors


@pytest.mark.unit
def test_a_box_is_a_270_with_its_style_around_its_paragraphs(tmp_path):
    box = _box_block([_para("Tip"), _para("Box text.")])
    chapters = [
        {
            "title": "One",
            "text": "x",
            "blocks": [_para("Before."), box, _para("After.")],
        }
    ]
    entries, styles, text, _ = _book(tmp_path, chapters)
    (b,) = [e for e in entries if str(e.get("$159")) == "$270"]
    assert [text(k) for k in b["$146"]] == ["Tip", "Box text."]
    st = {str(k): v for k, v in styles[str(b["$157"])].items()}
    assert {"$93", "$88", "$70", "$52", "$53", "$54", "$55", "$48", "$50"} <= set(st)
    assert int(st["$70"]) == 0xFFEEEEEE
    assert str(st["$48"]["$307"]) == "6.25" and str(st["$48"]["$306"]) == "$314"


@pytest.mark.unit
def test_a_larger_boxs_margins_are_in_its_own_ems(tmp_path):
    # `<div style="border:1px solid; font-size:150%; margin:1em 0">` in 16px
    # text: 1em of the box is 1.5em of the main text, 1.25 lh at 1.2em a
    # line, above and below. Divided by its size instead, the space under
    # the box shrinks to 0.56 lh, under half (#647).
    def sized(text, px):
        return {**_para(text), "block_style": {"font_size": px}}

    box = _box_block([sized("Boxed note.", 24.0)], font_px=24.0)
    box.update(font_px=24.0, margin_above=1.0, margin_below=1.0)
    prose = "Body text set at the book's own size. " * 4
    chapters = [
        {
            "title": "One",
            "text": "x",
            "blocks": [sized(prose, 16.0), box, sized(prose, 16.0)],
        }
    ]
    entries, styles, _text, _ = _book(tmp_path, chapters)
    (b,) = [e for e in entries if str(e.get("$159")) == "$270"]
    st = {str(k): v for k, v in styles[str(b["$157"])].items()}
    for key in ("$47", "$49"):
        assert (str(st[key]["$307"]), str(st[key]["$306"])) == ("1.25", "$310"), key


@pytest.mark.unit
def test_links_land_on_the_paragraphs_inside_a_box(tmp_path):
    from kfxgen.inline_style import make_link_flag

    box = _box_block([_para("First."), _para("Second.", ["c.xhtml#b"])])
    box["anchor_keys"] = ["c.xhtml"]  # the file's own key, on the box
    link = {
        "text": "to file to b",
        "spans": [
            (0, 7, frozenset({make_link_flag("c.xhtml")})),
            (8, 4, frozenset({make_link_flag("c.xhtml#b")})),
        ],
        "anchor_keys": [],
    }
    chapters = [
        {"title": "One", "text": "x", "blocks": [link]},
        {"title": "Two", "text": "y", "blocks": [_para("Lead."), box]},
    ]
    entries, _, text, anchors = _book(tmp_path, chapters)
    by_id = {e["$155"]: e for e in entries}
    landed = sorted(
        text(by_id[anchors[str(sp["$179"])]])
        for e in entries
        for sp in e.get("$142") or []
        if "$179" in sp
    )
    assert landed == ["First.", "Second."]


@pytest.mark.unit
def test_a_rebuilt_contents_pages_own_keys_land_on_its_heading(tmp_path):
    """The converter hands a rebuilt contents page the keys of the blocks it
    replaced (#436). They go on the page's first chunk, its heading, as keys
    of a dropped heading do (#62)."""
    from kfxgen.inline_style import make_link_flag

    back = {
        "text": "back to file to box",
        "spans": [
            (0, 7, frozenset({make_link_flag("toc.xhtml")})),
            (12, 7, frozenset({make_link_flag("toc.xhtml#box")})),
        ],
        "anchor_keys": [],
    }
    chapters = [
        {
            "title": "Contents",
            "text": "",
            "toc_links": [{"text": "One", "target_chapter_idx": 1}],
            "anchor_keys": ["toc.xhtml", "toc.xhtml#box"],
        },
        {"title": "One", "text": "x", "blocks": [_para("Body."), back]},
    ]
    entries, _, text, anchors = _book(tmp_path, chapters)
    by_id = {e["$155"]: e for e in entries}
    landed = [
        text(by_id[anchors[str(sp["$179"])]])
        for e in entries
        if text(e) == "back to file to box"
        for sp in e.get("$142") or []
        if "$179" in sp
    ]
    assert landed == ["Contents", "Contents"]


@pytest.mark.unit
def test_a_title_run_into_a_boxs_first_paragraph_prints_as_written(tmp_path):
    """ "Notes. A first note." opening a box: the book prints the title there,
    so kfxgen prints no heading and cuts nothing, as Kindle Previewer 4.0.3
    has it (QA on #651, my probe) and as for the paragraph unboxed (#468).
    The cut left ". A first note." in the box (#654)."""
    box = _box_block([_para("Notes. A first note."), _para("A second note.")])
    chapters = [{"title": "Notes", "text": box["text"], "blocks": [box]}]
    entries, _, text, _ = _book(tmp_path, chapters)
    (b,) = [e for e in entries if str(e.get("$159")) == "$270"]
    assert [text(k) for k in b["$146"]] == ["Notes. A first note.", "A second note."]
    assert [text(e) for e in entries if text(e)] == [
        "Notes. A first note.",
        "A second note.",
    ]


@pytest.mark.unit
def test_the_chapter_title_is_cut_from_a_boxs_first_paragraph(tmp_path):
    """A box whose first paragraph is the title alone: kfxgen's heading
    prints it, in the box (#646), and the paragraph is cut."""
    box = _box_block([_para("Notes"), _para("A first note.")])
    chapters = [{"title": "Notes", "text": box["text"], "blocks": [box]}]
    entries, _, text, _ = _book(tmp_path, chapters)
    assert [text(e) for e in entries if text(e)].count("Notes") == 1


@pytest.mark.unit
def test_a_title_split_over_a_boxs_first_lines_prints_them_as_written(tmp_path):
    """The chapter "IV—Dawn" opens with a box whose first two lines are "IV"
    and "Dawn": the label spells them out, so they print as written and
    kfxgen prints no heading, as for the lines unboxed (#552) and as Kindle
    Previewer 4.0.3 prints a boxed opener (my probe, #643). The cut ate them
    (#238) and their links with them."""
    box = _box_block([_para("IV"), _para("Dawn"), _para("The day began.")])
    chapters = [{"title": "IV—Dawn", "text": box["text"], "blocks": [box]}]
    entries, _, text, _ = _book(tmp_path, chapters)
    (b,) = [e for e in entries if str(e.get("$159")) == "$270"]
    assert [text(k) for k in b["$146"]] == ["IV", "Dawn", "The day began."]
    assert [text(e) for e in entries if text(e)] == ["IV", "Dawn", "The day began."]


@pytest.mark.unit
def test_ids_waiting_for_a_box_land_on_its_first_paragraph(tmp_path):
    """A paragraph holding only a picture the book doesn't have emits nothing;
    its ids wait for the next block (#291). When that is a box they go on its
    first paragraph, not the `$270` (#309 review)."""
    from kfxgen.converter import _make_img_token
    from kfxgen.inline_style import make_link_flag

    missing = {
        "text": _make_img_token("missing.png", "", None),
        "spans": [],
        "anchor_keys": ["c.xhtml#pic"],
        "anchor_offsets": {"c.xhtml#pic": 0},
    }
    box = _box_block([_para("First."), _para("Second.")])
    link = {
        "text": "to pic",
        "spans": [(0, 6, frozenset({make_link_flag("c.xhtml#pic")}))],
        "anchor_keys": [],
    }
    chapters = [
        {"title": "One", "text": "x", "blocks": [link]},
        {"title": "Two", "text": "y", "blocks": [_para("Lead."), missing, box]},
    ]
    entries, _, text, anchors = _book(tmp_path, chapters)
    by_id = {e["$155"]: e for e in entries}
    (target,) = [
        by_id[anchors[str(sp["$179"])]]
        for e in entries
        for sp in e.get("$142") or []
        if "$179" in sp
    ]
    assert str(target.get("$159")) == "$269" and text(target) == "First."


def _missing_picture(key):
    from kfxgen.converter import _make_img_token

    return {
        "text": _make_img_token("missing.png", "", None),
        "spans": [],
        "anchor_keys": [key],
        "anchor_offsets": {key: 0},
    }


@pytest.mark.unit
@pytest.mark.parametrize(
    ("blocks", "lands_on"),
    [
        pytest.param(
            lambda: [
                _para("Lead."),
                _missing_picture("c.xhtml#pic"),
                _box_block([_missing_picture("c.xhtml#in")]),
                _para("After."),
            ],
            "After.",
            id="box-then-paragraph",
        ),
        pytest.param(
            lambda: [
                _para("Lead."),
                _missing_picture("c.xhtml#pic"),
                _box_block([_missing_picture("c.xhtml#in")]),
            ],
            "Lead.",
            id="box-last-in-chapter",
        ),
        pytest.param(
            lambda: [
                _para("Lead."),
                {
                    **_box_block(
                        [_box_block([_missing_picture("c.xhtml#in")]), _para("Inside.")]
                    ),
                    "anchor_keys": ["c.xhtml#pic"],
                },
            ],
            "Inside.",
            id="nested-box",
        ),
    ],
)
def test_ids_waiting_for_a_box_with_no_content_go_to_the_next_block(
    tmp_path, blocks, lands_on
):
    """A box whose only paragraph emits nothing has no paragraph to take the
    ids waiting for it: they go on to the next block, as past any block that
    emits nothing (#434). It raised StopIteration."""
    from kfxgen.inline_style import make_link_flag

    link = {
        "text": "to pic",
        "spans": [(0, 6, frozenset({make_link_flag("c.xhtml#pic")}))],
        "anchor_keys": [],
    }
    chapters = [
        {"title": "One", "text": "x", "blocks": [link]},
        {"title": "Two", "text": "y", "blocks": blocks()},
    ]
    entries, _, text, anchors = _book(tmp_path, chapters)
    by_id = {e["$155"]: e for e in entries}
    (target,) = [
        by_id[anchors[str(sp["$179"])]]
        for e in entries
        for sp in e.get("$142") or []
        if "$179" in sp
    ]
    assert text(target) == lands_on


@pytest.mark.unit
@pytest.mark.parametrize(
    ("margins", "want"),
    [
        ({}, {"$54": "0.416667"}),
        (
            {"margin_above": 1.0, "margin_below": 0.5},
            {"$47": "0.833333", "$49": "0.416667", "$54": "0.416667"},
        ),
    ],
)
def test_a_box_writes_its_margins_on_it_and_its_padding_inside(tmp_path, margins, want):
    """A box's margins, as the converter placed them, in line heights, and
    its padding as declared, with no line of kfxgen's added, as Kindle
    Previewer 4.0.3 writes a box (#643). Before, every box had a line above
    and its bottom padding a line more, so its fill and border sat a line
    below the text (QA on #644)."""
    box = dict(_box_block([_para("Boxed.")]), **margins)
    chapters = [
        {
            "title": "One",
            "text": "x",
            "blocks": [_para("Before."), box, _para("After.")],
        }
    ]
    entries, styles, _, _ = _book(tmp_path, chapters)
    (b,) = [e for e in entries if str(e.get("$159")) == "$270"]
    st = {str(k): v for k, v in styles[str(b["$157"])].items()}
    assert {k: str(st[k]["$307"]) for k in ("$47", "$49", "$54") if k in st} == want


def _indented(text):
    return dict(_para(text), block_style={"indent": ("1", "$308")})


def _tiny_table(cells):
    rows = [
        {
            "group": "body",
            "anchor_ids": [],
            "anchor_keys": [],
            "cells": [
                {
                    "text": t,
                    "spans": [],
                    "anchor_ids": [],
                    "anchor_keys": [],
                    "anchor_offsets": {},
                    "block_style": None,
                    "header": False,
                    "colspan": 1,
                    "rowspan": 1,
                }
                for t in row
            ],
        }
        for row in cells
    ]
    return {
        "type": "table",
        "text": " ".join(t for r in cells for t in r),
        "spans": [],
        "anchor_ids": [],
        "anchor_keys": [],
        "anchor_offsets": {},
        "table": {
            "anchor_ids": [],
            "anchor_keys": [],
            "anchor_offsets": {},
            "rows": rows,
        },
    }


@pytest.mark.unit
def test_a_box_nests_a_table_and_a_box(tmp_path):
    """Kindle Previewer nests a `$278` and a `$270` inside the `$270` (#310)."""
    inner = _box_block([_para("Inner.")], border=None, padding=None)
    box = _box_block([_para("Outer."), _tiny_table([["a", "b"]]), inner, _para("End.")])
    chapters = [{"title": "One", "text": "x", "blocks": [_para("Before."), box]}]
    entries, _, text, _ = _book(tmp_path, chapters)
    outer = next(e for e in entries if str(e.get("$159")) == "$270")
    assert [str(k.get("$159")) for k in outer["$146"]] == [
        "$269",
        "$278",
        "$270",
        "$269",
    ]
    assert text(outer["$146"][2]["$146"][0]) == "Inner."


@pytest.mark.unit
def test_the_title_is_cut_from_a_boxs_table_as_from_a_table(tmp_path):
    """A box opening with a table: the title is cut from the table's first
    row, as from a table on its own (#219), and prints once. It used to
    stay in the table and print twice (#344)."""
    box = _box_block([_tiny_table([["One", "x"]]), _para("Text.")])
    chapters = [{"title": "One", "text": box["text"], "blocks": [box]}]
    entries, _, text, _ = _book(tmp_path, chapters)
    texts = [text(e) for e in entries if text(e)]
    assert texts.count("One") == 1
    assert "x" in texts and "Text." in texts


@pytest.mark.unit
def test_a_box_opening_with_a_picture_keeps_its_bottom_padding(tmp_path):
    """A picture has no line of space above, so the box's bottom padding
    isn't grown to match one (#310)."""
    from kfxgen.converter import _make_img_token

    pic = _para(_make_img_token("p.png", "", None))
    box = _box_block([pic, _para("Caption.")])
    chapters = [{"title": "One", "text": "x", "blocks": [_para("Before."), box]}]
    entries, styles, _, _ = _book(tmp_path, chapters)
    b = next(e for e in entries if str(e.get("$159")) == "$270")
    st = {str(k): v for k, v in styles[str(b["$157"])].items()}
    assert str(st["$54"]["$307"]) == "0.416667"


@pytest.mark.unit
def test_a_title_split_over_a_paragraph_and_a_boxed_table_is_cut_as_without_the_box(
    tmp_path,
):
    """The split cut reads a boxed table's rows as lines, as a table's on its
    own (#219): the title's row goes, and with it the table it emptied
    (#344, QA review). It used to stop at the table and keep the row."""
    box = _box_block([_para("IV"), _tiny_table([["Dawn"]]), _para("Text.")])
    chapters = [{"title": "IV—Dawn", "text": box["text"], "blocks": [box]}]
    entries, _, text, _ = _book(tmp_path, chapters)
    texts = [text(e) for e in entries if text(e)]
    assert texts == ["IV—Dawn", "Text."]


_SHADE = {"background-color": "#eeeeee"}


@pytest.mark.unit
@pytest.mark.parametrize(
    "opening",
    [
        "<table><tr><td><h1>The Harbour</h1><p>A quiet morning.</p></td></tr></table>",
        "<table><tr><td><h1>The Harbour</h1></td></tr>"
        "<tr><td><p>A quiet morning.</p></td></tr></table>",
    ],
    ids=["one cell", "two rows"],
)
def test_a_title_in_a_table_in_a_box_prints_once(tmp_path, opening):
    """#344's books, through the converter: a heading and subtitle in a
    table inside a shaded box printed "The Harbour" twice."""
    from lxml import etree

    from kfxgen.converter import extract_blocks_from_html

    doc = etree.fromstring(
        (
            '<html xmlns="http://www.w3.org/1999/xhtml"><body>'
            f'<div class="shade">{opening}</div><p>Harbour text.</p></body></html>'
        ).encode()
    )
    blocks = extract_blocks_from_html(
        doc,
        style_resolver=lambda e: _SHADE if e.get("class") == "shade" else {},
        native_tables=True,
        base_href="c1.xhtml",
    )
    assert blocks[0].get("type") == "box"
    text_all = "\n\n".join(b["text"] for b in blocks)
    chapters = [{"title": "The Harbour", "text": text_all, "blocks": blocks}]
    entries, _, text, _ = _book(tmp_path, chapters)
    texts = [text(e) for e in entries if text(e)]
    assert texts == ["The Harbour", "A quiet morning.", "Harbour text."]


@pytest.mark.unit
def test_a_link_to_a_cell_in_a_boxed_table_lands_on_the_cell(tmp_path):
    from kfxgen.inline_style import make_link_flag

    table = _tiny_table([["a", "b"]])
    cell = table["table"]["rows"][0]["cells"][1]
    cell["anchor_keys"], cell["anchor_offsets"] = ["c.xhtml#c"], {"c.xhtml#c": 0}
    box = _box_block([_para("First."), table])
    box["anchor_keys"] = ["c.xhtml#c"]  # the box names every id inside it
    link = {
        "text": "to cell",
        "spans": [(0, 7, frozenset({make_link_flag("c.xhtml#c")}))],
        "anchor_keys": [],
    }
    chapters = [
        {"title": "One", "text": "x", "blocks": [link]},
        {"title": "Two", "text": "y", "blocks": [_para("Lead."), box]},
    ]
    entries, _, text, anchors = _book(tmp_path, chapters)
    by_id = {e["$155"]: e for e in entries}
    (target,) = [
        by_id[anchors[str(sp["$179"])]]
        for e in entries
        for sp in e.get("$142") or []
        if "$179" in sp
    ]
    assert text(target) == "b"


@pytest.mark.unit
@pytest.mark.parametrize(
    "title, inner_kids",
    [
        # Split over the nested box's lines: they print as written (#552,
        # #643), once.
        ("IV—Dawn", ["IV", "Dawn"]),
        ("Dawn", ["Dawn"]),  # whole, in its first line
    ],
)
def test_a_title_inside_a_nested_box_prints_once(tmp_path, title, inner_kids):
    """A library book opens chapters with a box holding a box holding the
    title: it printed twice until the cuts followed the nested box (#310)."""
    inner = _box_block([_para(t) for t in inner_kids], border=None, padding=None)
    outer = _box_block([inner, _para("The day began.")])
    chapters = [{"title": title, "text": outer["text"], "blocks": [outer]}]
    entries, _, text, _ = _book(tmp_path, chapters)
    want = inner_kids if len(inner_kids) > 1 else [title]
    assert [text(e) for e in entries if text(e)] == want + ["The day began."]


# ── #318: the title cut stops only between words ─────────────────────────────


@pytest.mark.unit
@pytest.mark.parametrize(
    "text, title, cut",
    [
        ("After the storm.", "A", False),
        ("It was a cold morning.", "I", False),
        ("12 March. The wind dropped.", "1", False),
        ("1st of May.", "1", False),
        ("I'm here.", "I", False),
        ("I’m here.", "I", False),
        ("Notes's end.", "Notes", False),
        ("A storm.", "A", True),
        ("I. It was cold.", "I", True),
        ("1 March.", "1", True),
        ("Notes. A first note.", "Notes", True),
        ("Notes", "Notes", True),
        ("CHAPTER ONE", "Chapter One", True),
        ("Part1", "Part", True),
        ("Other text.", "Notes", False),
        ("第一章天下大势", "第一章", True),
        ("第一章 天下大势", "第一章", True),
    ],
)
def test_the_title_is_cut_only_as_whole_words(text, title, cut):
    from kfxgen.native_generator import _opens_with_title

    assert _opens_with_title(text, title) is cut


def _printed(tmp_path, chapters):
    entries, _, text, _ = _book(tmp_path, chapters)
    return [text(e) for e in entries if text(e)]


@pytest.mark.unit
def test_a_short_label_does_not_cut_the_first_word(tmp_path):
    # The issue's three chapters: no heading in the file, and the contents
    # label is the first letters of the first paragraph.
    rows = [
        ("A", "After the storm the harbour was quiet.", "The boats were in."),
        ("I", "It was a cold morning.", "The boats went out."),
        ("1", "12 March. The wind dropped.", "The boats came back."),
    ]
    chapters = [
        {"title": t, "text": f"{a}\n\n{b}", "blocks": [_para(a), _para(b)]}
        for t, a, b in rows
    ]
    assert _printed(tmp_path, chapters) == [x for r in rows for x in r]


@pytest.mark.unit
def test_a_short_label_does_not_cut_the_first_word_of_text_alone(tmp_path):
    # A chapter with no blocks prints its text whole too.
    chapters = [{"title": "I", "text": "It was a cold morning."}]
    assert _printed(tmp_path, chapters) == ["I", "It was a cold morning."]


@pytest.mark.unit
def test_a_short_label_does_not_cut_a_boxs_first_word(tmp_path):
    box = _box_block([_para("It was a cold morning."), _para("Then rain.")])
    chapters = [{"title": "I", "text": box["text"], "blocks": [box]}]
    assert _printed(tmp_path, chapters) == ["I", "It was a cold morning.", "Then rain."]


@pytest.mark.unit
def test_a_short_label_does_not_cut_a_tables_first_word(tmp_path):
    table = _table_block([["It was", "a cold morning."]])
    chapters = [{"title": "I", "text": table["text"], "blocks": [table]}]
    assert _printed(tmp_path, chapters) == ["I", "It was", "a cold morning."]


# ── #230: scene breaks ───────────────────────────────────────────────────────


def _rule(above=0.5, below=0.5):
    return {
        "type": "rule",
        "text": "",
        "spans": [],
        "anchor_keys": [],
        "rule": {"space_above": above, "space_below": below},
    }


def _spaced(para, em):
    return dict(para, space_above=em)


def _lh(style, key):
    v = {str(k): x for k, x in style.items()}.get(key)
    return None if v is None else str(v["$307"]) + str(v["$306"])


@pytest.mark.unit
def test_a_rule_is_a_596_between_its_paragraphs(tmp_path):
    chapters = [
        {
            "title": "One",
            "text": "x",
            "blocks": [_para("Before."), _rule(2.0, 1.0), _para("After.")],
        }
    ]
    entries, styles, text, _ = _book(tmp_path, chapters)
    kinds = [str(e["$159"]) if text(e) is None else text(e) for e in entries]
    assert kinds == ["One", "Before.", "$596", "After."]
    (rule,) = [e for e in entries if str(e["$159"]) == "$596"]
    assert "$145" not in {str(k) for k in rule}
    st = styles[str(rule["$157"])]
    assert (_lh(st, "$47"), _lh(st, "$49")) == ("1.66667$310", "0.833333$310")


@pytest.mark.unit
def test_a_rule_at_a_chapters_start_or_end_is_not_written(tmp_path):
    """A page break separates chapters already; Gutenberg puts an <hr>
    before each chapter heading."""
    chapters = [
        {"title": "One", "text": "x", "blocks": [_rule(), _para("A."), _rule()]},
        {"title": "Two", "text": "x", "blocks": [_para("B."), _rule()]},
    ]
    entries, _, _, _ = _book(tmp_path, chapters)
    assert not [e for e in entries if str(e["$159"]) == "$596"]


@pytest.mark.unit
@pytest.mark.parametrize(
    "para, em, expected",
    [
        # Unindented: a line (1.2em) of space already; more is written.
        (_para("B."), 2.0, "1.66667$310"),
        (_para("B."), 1.2, "1$310"),
        (_para("B."), 0.5, "1$310"),
        # Indented: no space of its own; any is written.
        (_indented("B."), 1.5, "1.25$310"),
        (_indented("B."), 0.6, "0.5$310"),
    ],
)
def test_space_above_beyond_kfxgens_own_spacing_is_written(
    tmp_path, para, em, expected
):
    """1em, calibre's own paragraph margin, is not a break; more is."""
    chapters = [
        {"title": "One", "text": "x", "blocks": [_para("A."), _spaced(para, em)]}
    ]
    entries, styles, text, _ = _book(tmp_path, chapters)
    (b,) = [e for e in entries if text(e) == "B."]
    assert _lh(styles[str(b["$157"])], "$47") == expected


@pytest.mark.unit
def test_space_above_goes_on_a_long_paragraphs_one_entry(tmp_path):
    """A long paragraph is one entry (#226), and it carries the space."""
    long = "word " * 600
    chapters = [
        {
            "title": "One",
            "text": "x",
            "blocks": [_para("A."), _spaced(_para(long.strip()), 2.4)],
        }
    ]
    entries, styles, text, _ = _book(tmp_path, chapters)
    pieces = [e for e in entries if (text(e) or "").startswith("word")]
    assert [_lh(styles[str(e["$157"])], "$47") for e in pieces] == ["2$310"]


@pytest.mark.unit
def test_a_rule_takes_one_position_like_a_picture(tmp_path):
    from tests._kfx_introspect import by_type, load_fragments, val

    out = tmp_path / "r.kfx"
    NativeKFXGenerator().generate_full_book(
        title="T",
        author="A",
        chapters=[
            {
                "title": "One",
                "text": "x",
                "blocks": [_para("Before."), _rule(), _para("After.")],
            }
        ],
        output_path=str(out),
    )
    frags = load_fragments(out)
    (story,) = by_type(frags, "$259")
    eids = [int(e["$155"]) for e in val(story)["$146"]]
    rule_eid = eids[2]
    pos = {int(p["$185"]): int(p["$184"]) for p in val(by_type(frags, "$265")[0])}
    after = pos[eids[3]]
    assert after - pos[rule_eid] == 1


@pytest.mark.unit
def test_a_chapters_first_paragraph_takes_no_break_space(tmp_path):
    chapters = [
        {
            "title": "One",
            "text": "x",
            "blocks": [_spaced(_para("A."), 2.4), _para("B.")],
        }
    ]
    entries, styles, text, _ = _book(tmp_path, chapters)
    (a,) = [e for e in entries if text(e) == "A."]
    assert _lh(styles[str(a["$157"])], "$47") == "1$310"


@pytest.mark.unit
def test_a_rule_under_the_chapter_heading_is_written(tmp_path):
    """The book's own heading is cut as the chapter title; a rule under it
    stays under kfxgen's heading, where a browser draws it. The rule at the
    chapter's end is not written."""
    chapters = [
        {
            "title": "One",
            "text": "One\n\nA.",
            "blocks": [_para("One"), _rule(), _para("A."), _rule()],
        }
    ]
    entries, _, text, _ = _book(tmp_path, chapters)
    kinds = [str(e["$159"]) if text(e) is None else text(e) for e in entries]
    assert kinds == ["One", "$596", "A."]


# ── #331: tight lines ────────────────────────────────────────────────────────


@pytest.mark.unit
def test_a_tight_line_has_no_space_above(tmp_path):
    chapters = [
        {
            "title": "One",
            "text": "x",
            "blocks": [
                _para("Before."),
                _para("Line 1"),
                dict(_para("Line 2"), tight=True),
            ],
        }
    ]
    entries, styles, text, _ = _book(tmp_path, chapters)
    above = {text(e): _lh(styles[str(e["$157"])], "$47") for e in entries if text(e)}
    assert above["Line 1"] == "1$310"
    assert above["Line 2"] is None


@pytest.mark.unit
def test_a_chapter_that_is_only_its_title_keeps_its_blocks_keys():
    """The title cut takes the chapter's only block; its keys, such as an
    id at the previous file's end moved onto it (#338), must still name
    the chapter, or every link to them goes dead."""
    gen = NativeKFXGenerator()
    gen._resolved_image_refs = set()
    gen.image_resources = {}
    ch = gen._build_chapter_content(
        [
            {
                "title": "One",
                "text": "One\n\nA.",
                "blocks": [_para("One"), _para("A.")],
            },
            {
                "title": "To Dr LEWIS.",
                "text": "To Dr LEWIS.",
                "blocks": [_para("To Dr LEWIS.", keys=["a.xhtml#link2H_4_0022"])],
            },
        ]
    )
    keys = [k for c in ch["all_chunks"] for k in c.get("anchor_keys") or []]
    assert "a.xhtml#link2H_4_0022" in keys


@pytest.mark.unit
def test_a_paragraphs_leading_nbsps_reach_the_kfx(tmp_path):
    """#244: the book's own indent, set with non-breaking spaces."""
    chapters = [
        {
            "title": "One",
            "text": "x",
            "blocks": [_para("A."), _para("    Indented")],
        }
    ]
    entries, _, text, _ = _book(tmp_path, chapters)
    assert "    Indented" in [text(e) for e in entries]


@pytest.mark.unit
def test_a_nbsp_beside_a_picture_is_not_an_entry_of_its_own(tmp_path):
    """#244 A/B: pg120 had 41 entries of a lone non-breaking space, the
    text between a picture and the paragraph's end."""
    gen = NativeKFXGenerator()
    gen._resolved_image_refs = set()
    gen.image_resources = {"p.png": ("img1", "p.png")}
    gen._image_dims = {}
    ch = gen._build_chapter_content(
        [
            {
                "title": "One",
                "text": "x",
                "blocks": [_para("A."), _para(" \x00IMG\x01p.png\x01\x00 ")],
            }
        ]
    )
    texts = [c["text"] for c in ch["all_chunks"] if c.get("type") == "text"]
    assert all(t.strip() for t in texts)


@pytest.mark.unit
def test_a_boxed_table_printing_the_title_is_kept_with_its_keys():
    """A box opening with a one-cell table that prints the chapter title:
    the table is kept and prints the title, and kfxgen writes no heading of
    its own (#470). Links to the table land on its row. (Before #470 the
    cut dropped this table, #344; a table it still drops is the split-title
    test below.)"""
    table = _tiny_table([["One"]])
    table["anchor_keys"] = ["c.xhtml#t"]
    box = _box_block([table, _para("Text.")])
    gen = NativeKFXGenerator()
    gen._resolved_image_refs = set()
    gen.image_resources = {}
    ch = gen._build_chapter_content(
        [{"title": "One", "text": box["text"], "blocks": [box]}]
    )
    chunks = ch["all_chunks"]
    # When the title check misses the table, the cut drops it and kfxgen's
    # heading prints "One" above the box, so the texts alone read the same
    # as when it is kept.
    opened = [c.get("node") for c in chunks if c.get("type") == "open"]
    assert opened[:2] == ["box", "table"]
    assert "row" in opened
    # The title prints once, from the table's cell, inside the box.
    texts = [(i, c["text"]) for i, c in enumerate(chunks) if c.get("type") == "text"]
    assert [t for _, t in texts] == ["One", "Text."]
    table_at = next(i for i, c in enumerate(chunks) if c.get("node") == "table")
    assert texts[0][0] > table_at
    (row,) = [c for c in chunks if c.get("node") == "row"]
    assert row["anchor_keys"] == ["c.xhtml#t"]
    keys = [k for c in chunks for k in c.get("anchor_keys") or []]
    assert keys.count("c.xhtml#t") == 1


@pytest.mark.unit
@pytest.mark.parametrize(
    "wrap",
    [
        lambda t: [_box_block([_box_block([t, _para("Text.")])])],
        lambda t: [_rule(), t, _para("Text.")],
        lambda t: [_rule(), _box_block([t, _para("Text.")])],
    ],
    ids=["box-in-box", "rule-first", "rule-then-box"],
)
def test_a_title_table_under_a_rule_or_two_boxes_is_kept(wrap):
    # The title table is found through every box it opens and past a rule
    # before it (Gutenberg puts an <hr> before chapter headings, #230). Not
    # found, the table is dropped or the title prints twice.
    table = _tiny_table([["One"]])
    table["anchor_keys"] = ["c.xhtml#t"]
    blocks = wrap(table)
    gen = NativeKFXGenerator()
    gen._resolved_image_refs = set()
    gen.image_resources = {}
    ch = gen._build_chapter_content(
        [
            {
                "title": "One",
                "text": "\n\n".join(b["text"] for b in blocks),
                "blocks": blocks,
            }
        ]
    )
    chunks = ch["all_chunks"]
    opened = [c.get("node") for c in chunks if c.get("type") == "open"]
    assert opened.count("table") == 1
    assert [c["text"] for c in chunks if c.get("type") == "text"] == ["One", "Text."]
    (row,) = [c for c in chunks if c.get("node") == "row"]
    assert row["anchor_keys"] == ["c.xhtml#t"]


@pytest.mark.unit
def test_a_contents_page_opening_with_a_title_table_keeps_its_heading():
    # A contents page (one with links to its entries) opening with a table
    # that prints "Contents": the #470 rule that keeps the table in place
    # of kfxgen's heading leaves contents pages out, and "Contents" prints
    # first. Applied to a contents page, the rule would leave it with no
    # heading.
    gen = NativeKFXGenerator()
    gen._resolved_image_refs = set()
    gen.image_resources = {}
    ch = gen._build_chapter_content(
        [
            {
                "title": "Contents",
                "text": "Contents\n\nAlpha",
                "blocks": [_tiny_table([["Contents"]]), _para("Alpha")],
                "toc_links": [{"text": "Alpha", "target_chapter_idx": 1, "level": 0}],
            },
            {
                "title": "Alpha",
                "text": "Alpha\n\nBody.",
                "blocks": [_para("Alpha"), _para("Body.")],
            },
        ]
    )
    texts = [c["text"] for c in ch["all_chunks"] if c.get("type") == "text"]
    assert texts[:2] == ["Contents", "Alpha"]


@pytest.mark.unit
def test_a_boxed_table_eaten_by_a_split_title_hands_its_keys_to_the_chapter():
    """The title "IV—Dawn" split over a boxed paragraph and a table's only
    row: the cut drops the table (#344). Its id must still land somewhere,
    or a link to it has no target in the book; so must the id of the
    paragraph cut before it, carried along with the table's."""
    table = _tiny_table([["Dawn"]])
    table["anchor_keys"] = ["c.xhtml#t"]
    number = _para("IV")
    number["anchor_keys"] = ["c.xhtml#iv"]
    box = _box_block([number, table, _para("Text.")])
    gen = NativeKFXGenerator()
    gen._resolved_image_refs = set()
    gen.image_resources = {}
    ch = gen._build_chapter_content(
        [{"title": "IV—Dawn", "text": box["text"], "blocks": [box]}]
    )
    chunks = ch["all_chunks"]
    # The table really went: only the title and the paragraph after it print.
    assert [c["text"] for c in chunks if c.get("type") == "text"] == [
        "IV—Dawn",
        "Text.",
    ]
    keys = [k for c in chunks for k in c.get("anchor_keys") or []]
    assert keys.count("c.xhtml#t") == 1
    assert keys.count("c.xhtml#iv") == 1


# ── #346: a chapter opening with a picture and then its title ────────────────


def _chapter_texts(tmp_path, blocks, title="The Harbour"):
    gen = NativeKFXGenerator()
    gen._resolved_image_refs = set()
    gen.image_resources = {"p.png": ("img1", "p.png"), "q.png": ("img2", "q.png")}
    gen._image_dims = {}
    text_all = "\n\n".join(b["text"] for b in blocks)
    ch = gen._build_chapter_content(
        [{"title": title, "text": text_all, "blocks": blocks}]
    )
    # kfxgen's own heading is the one text chunk built without the book's
    # block style; it is marked "H:".
    return [
        "[picture]"
        if c.get("type") == "image"
        else ("" if "block_style" in c else "H:") + c["text"]
        for c in ch["all_chunks"]
        if c.get("type") in ("image", "text")
    ]


@pytest.mark.unit
@pytest.mark.parametrize(
    "blocks",
    [
        lambda: [_para(_pic("p.png")), _para("The Harbour"), _para("A quiet morning.")],
        lambda: [
            _box_block(
                [_para(_pic("p.png")), _para("The Harbour"), _para("A quiet morning.")]
            )
        ],
        lambda: [
            _para(_pic("p.png")),
            _para(_pic("q.png")),
            _para("The Harbour"),
            _para("A quiet morning."),
        ],
    ],
    ids=["picture", "in a box", "two pictures"],
)
def test_a_chapter_opening_with_a_picture_then_its_title_prints_it_once(
    tmp_path, blocks
):
    """#346: kfxgen printed its heading, then the picture, then the book's
    own heading. Its heading is left out, and the page reads as the book
    and Kindle Previewer have it: picture, then title."""
    texts = _chapter_texts(tmp_path, blocks())
    assert [t for t in texts if "Harbour" in t] == ["The Harbour"]
    assert texts.index("[picture]") < texts.index("The Harbour")


@pytest.mark.unit
def test_a_title_in_other_case_and_spacing_after_a_picture_prints_once(tmp_path):
    """The book's heading set in capitals, or with a line break, is still
    the title: it prints, and kfxgen's heading is left out (#346)."""
    blocks = [_para(_pic("p.png")), _para("THE\n HARBOUR"), _para("Text.")]
    assert _chapter_texts(tmp_path, blocks) == ["[picture]", "THE\n HARBOUR", "Text."]


@pytest.mark.unit
@pytest.mark.parametrize(
    "blocks, expected",
    [
        # The title first: kfxgen's heading prints and the title is cut.
        (
            lambda: [_para("The Harbour"), _para(_pic("p.png")), _para("Text.")],
            ["H:The Harbour", "[picture]", "Text."],
        ),
        # A picture, then text that isn't the title: kfxgen's heading prints.
        (
            lambda: [_para(_pic("p.png")), _para("Morning came.")],
            ["H:The Harbour", "[picture]", "Morning came."],
        ),
        # A picture, then a sentence that only starts with the title's
        # words: it is prose, not the book's heading, and kfxgen's heading
        # prints (#347 QA).
        (
            lambda: [
                _para(_pic("p.png")),
                _para("The Harbour lay quiet that morning."),
            ],
            ["H:The Harbour", "[picture]", "The Harbour lay quiet that morning."],
        ),
        # Only a picture: no heading over it, as before (#33).
        (lambda: [_para(_pic("p.png"))], ["[picture]"]),
    ],
    ids=["title first", "no title after", "sentence after", "picture only"],
)
def test_other_openings_keep_their_heading(tmp_path, blocks, expected):
    assert _chapter_texts(tmp_path, blocks()) == expected


@pytest.mark.unit
@pytest.mark.parametrize(
    "first, expected",
    [
        # #468: a paragraph that runs the title into its text prints it
        # there. It stays whole, not cut into a heading and its tail, and
        # kfxgen prints no heading over it, as Kindle Previewer has it.
        (
            {"text": "The Harbour lay quiet that morning."},
            ["The Harbour lay quiet that morning.", "Text."],
        ),
        # A paragraph that is the title alone is the book's heading: printed
        # once, as the book writes it (#64, #409).
        (
            {"text": "The Harbour."},
            ["H:The Harbour.", "Text."],
        ),
        # A book heading that starts with the title prints whole, as the
        # book writes it (#481).
        (
            {"text": "The Harbour at Dawn", "heading": True},
            ["H:The Harbour at Dawn", "Text."],
        ),
    ],
    ids=["sentence", "title-alone", "heading"],
)
def test_a_chapter_opening_with_the_titles_words(tmp_path, first, expected):
    blocks = [{**_para(first["text"]), **first}, _para("Text.")]
    assert _chapter_texts(tmp_path, blocks) == expected


# ── #226: a paragraph over 2,000 characters stays one paragraph ─────────────


def _long_paragraph_book(tmp_path, block):
    gen = NativeKFXGenerator()
    out = tmp_path / "t.kfx"
    gen.generate_full_book(
        "T",
        "A",
        [{"title": "Chapter", "text": block["text"], "blocks": [block]}],
        output_path=str(out),
    )
    frags = load_fragments(out)
    content = {
        str(val(f)["name"]): list(val(f)["$146"]) for f in by_type(frags, "$145")
    }
    entries = [
        e
        for st in by_type(frags, "$259")
        for e in iter_entries(val(st)["$146"])
        if "$145" in e
    ]
    texts = [
        str(content[str(e["$145"]["name"])][int(e["$145"]["$403"])]) for e in entries
    ]
    locations = [
        (int(loc["$155"]), int(loc["$143"]))
        for f in by_type(frags, "$550")
        for group in val(f)
        for loc in group["$182"]
    ]
    return entries, texts, locations


_WORDS = "The load contained all my provisions, some clothes, and all my shoes. "


@pytest.mark.unit
def test_a_paragraph_over_2000_characters_is_one_entry(tmp_path):
    """#226: the paragraph was cut every 2,000 characters, often inside a
    word, and the Kindle drew each piece as a new paragraph. Kindle
    Previewer writes it as one entry (23,250 characters in pg22210)."""
    text = _WORDS * 70  # 4,970 characters
    _, texts, _ = _long_paragraph_book(tmp_path, _para(text))
    assert texts == ["Chapter", text.strip()]


@pytest.mark.unit
def test_a_span_across_2000_characters_stays_one_span(tmp_path):
    from kfxgen.inline_style import FLAG_ITALIC

    text = (_WORDS * 40).strip()
    block = {**_para(text), "spans": [(1990, 30, frozenset({FLAG_ITALIC}))]}
    entries, _, _ = _long_paragraph_book(tmp_path, block)
    spans = [(int(s["$143"]), int(s["$144"])) for s in entries[1].get("$142") or []]
    assert spans == [(1990, 30)]


@pytest.mark.unit
def test_an_anchor_past_2000_characters_keeps_its_offset(tmp_path):
    """The anchor sits in the one entry at its own offset; it was rebased
    into the piece holding it while the paragraph was cut (#53, #79)."""
    text = (_WORDS * 40).strip()
    gen = NativeKFXGenerator()
    gen.generate_full_book(
        title="T",
        author="A",
        chapters=_round_trip_chapters(text, 2500),
        output_path=str(tmp_path / "o.kfx"),
    )
    offsets = {off for _pos, off in dict(_anchor_named_by_return_link(gen)).values()}
    assert 2500 in offsets


@pytest.mark.unit
def test_an_anchor_at_a_long_paragraphs_end_stays_at_the_end(tmp_path):
    """An id clamped to the paragraph's very end has no character after it.
    It belongs at the end of the one entry, on its last character as Kindle
    Previewer places it (#487), not at its start, which would land a link
    2,000 or more characters early."""
    text = (_WORDS * 40).strip()
    gen = NativeKFXGenerator()
    gen.generate_full_book(
        title="T",
        author="A",
        chapters=_round_trip_chapters(text, len(text)),
        output_path=str(tmp_path / "o.kfx"),
    )
    offsets = {off for _pos, off in dict(_anchor_named_by_return_link(gen)).values()}
    assert len(text) - 1 in offsets


# ── #227: a location every 110 positions, so progress follows the text ──────


def _location_book(tmp_path, chapters):
    """(locations as (entry index or "section N", offset), text entries)."""
    out = tmp_path / "loc.kfx"
    NativeKFXGenerator().generate_full_book(
        title="T", author="A", chapters=chapters, output_path=str(out)
    )
    frags = load_fragments(out)
    sections = {
        int(val(f)["$141"][0]["$155"]): f"section {i}"
        for i, f in enumerate(by_type(frags, "$260"))
    }
    entries = [
        e for st in by_type(frags, "$259") for e in iter_entries(val(st)["$146"])
    ]
    names = {int(e["$155"]): i for i, e in enumerate(entries)}
    names.update(sections)
    return [
        (names[int(loc["$155"])], int(loc["$143"]))
        for f in by_type(frags, "$550")
        for group in val(f)
        for loc in group["$182"]
    ]


def _plain_chapter(*lengths):
    blocks = [_para("x" * n) for n in lengths]
    return {
        "title": "C",
        "text": "\n\n".join(b["text"] for b in blocks),
        "blocks": blocks,
        "_omit_title_heading": True,
    }


@pytest.mark.unit
def test_locations_fall_every_110_positions_through_the_text(tmp_path):
    """#227: one location per paragraph made the Paperwhite's progress %
    count paragraphs, not text. A location every 110 positions, as kfxlib
    writes one for a Kindle Previewer book, makes it follow the text.

    The section takes position 0, so the paragraphs start at 1: the first
    (50) holds 1-50, the second (300) 51-350, the third (50) 351-400."""
    locations = _location_book(tmp_path, [_plain_chapter(50, 300, 50)])
    assert locations == [("section 0", 0), (1, 59), (1, 169), (1, 279)]


@pytest.mark.unit
def test_each_section_starts_a_location(tmp_path):
    """The count starts again at each section, as in kfxlib."""
    locations = _location_book(tmp_path, [_plain_chapter(150), _plain_chapter(20)])
    assert locations == [("section 0", 0), (0, 109), ("section 1", 0)]


@pytest.mark.unit
def test_a_picture_takes_one_position_between_locations(tmp_path):
    chapter = _plain_chapter(108)
    chapter["blocks"] = [*chapter["blocks"], _para(_pic("a.png")), _para("y" * 50)]
    gen_images = {"a.png": MINIMAL_JPEG}
    out = tmp_path / "pic.kfx"
    NativeKFXGenerator().generate_full_book(
        title="T",
        author="A",
        chapters=[chapter],
        output_path=str(out),
        images=gen_images,
    )
    frags = load_fragments(out)
    entries = [
        e for st in by_type(frags, "$259") for e in iter_entries(val(st)["$146"])
    ]
    kinds = [str(e["$159"]) for e in entries]
    locs = [
        (int(loc["$155"]), int(loc["$143"]))
        for f in by_type(frags, "$550")
        for group in val(f)
        for loc in group["$182"]
    ]
    # Section at 0, text 1-108, picture 109, text from 110: the second
    # location is the last paragraph's first character.
    assert kinds == ["$269", "$271", "$269"]
    assert locs[1] == (int(entries[2]["$155"]), 0)


@pytest.mark.unit
def test_a_location_on_a_link_container_is_the_containers(tmp_path):
    """A linked picture's container takes no position of its own (#355). When a
    location falls on it, kfxlib's generate_approximate_locations puts the
    location on the container, not on the picture that shares its position."""
    from kfxgen.inline_style import make_link_flag

    pic = _pic("a.png")
    linked = _para(pic)
    linked["spans"] = [(0, len(pic), frozenset({make_link_flag("c.xhtml#t")}))]
    chapter = _plain_chapter(109)
    chapter["blocks"] = [
        *chapter["blocks"],
        linked,
        _para("y" * 50, ("c.xhtml#t",)),
    ]
    out = tmp_path / "pic.kfx"
    NativeKFXGenerator().generate_full_book(
        title="T",
        author="A",
        chapters=[chapter],
        output_path=str(out),
        images={"a.png": MINIMAL_JPEG},
    )
    frags = load_fragments(out)
    entries = [
        e for st in by_type(frags, "$259") for e in iter_entries(val(st)["$146"])
    ]
    locs = [
        (int(loc["$155"]), int(loc["$143"]))
        for f in by_type(frags, "$550")
        for group in val(f)
        for loc in group["$182"]
    ]
    # Section at 0, text 1-109, then the container and its picture both at
    # 110: the second location is the container's.
    assert [str(e["$159"]) for e in entries] == ["$269", "$269", "$271", "$269"]
    assert entries[1].get("$142")
    assert locs[1] == (int(entries[1]["$155"]), 0)


def test_entity_dependencies_list_every_picture_in_kfxlibs_order():
    """`$253` (#456): a section lists every picture its storyline shows, and
    each picture its raw data, sorted by fragment type then id as kfxlib
    sorts them, whatever order the text uses them in. Six pictures, so an
    unsorted list (a set's order) can't pass by chance; `img_10` pins the
    plain string order kfxlib's `sort_key` uses."""
    from kfxgen.kfxlib_minimal.ion import IonStruct
    from kfxgen.kfxlib_minimal.yj_container import YJFragment
    from kfxgen.native_generator import _entity_dependencies

    pictures = ["img_4", "img_10", "img_0", "img_3", "img_1", "img_2"]
    fragments = [
        YJFragment(
            ftype="$260",
            fid="c0",
            value=IonStruct(
                IS("$174"), IS("c0"), IS("$141"), [IonStruct(IS("$176"), IS("l0"))]
            ),
        ),
        YJFragment(
            ftype="$259",
            fid="l0",
            value=IonStruct(
                IS("$176"),
                IS("l0"),
                IS("$146"),
                [IonStruct(IS("$175"), IS(p)) for p in pictures],
            ),
        ),
    ]
    for p in pictures:
        fragments.append(
            YJFragment(
                ftype="$164",
                fid=p,
                value=IonStruct(IS("$175"), IS(p), IS("$165"), p + "_raw"),
            )
        )
        fragments.append(YJFragment(ftype="$417", fid=p + "_raw", value=IonBLOB(b"x")))

    got = [
        (str(d["$155"]), [str(x) for x in d["$254"]])
        for d in _entity_dependencies(fragments)
    ]
    ordered = sorted(pictures)
    assert ordered[:2] == ["img_0", "img_1"] and "img_10" in ordered[2:3]
    assert got == [("c0", ordered)] + [(p, [p + "_raw"]) for p in ordered]


@pytest.mark.parametrize(
    "names,max_id",
    [
        # Local names of Kindle Previewer 4.0.3's KPFs (P456 probes, #456) and
        # the `$538` max_id it wrote for each.
        (
            [
                "c0",
                "c0-ad",
                "c0-spm",
                "dE",
                "i3",
                "i5",
                "i7",
                "l4",
                "n9",
                "nB",
                "s6",
                "s8",
            ],
            15,
        ),
        (
            [
                "c0",
                "c0-ad",
                "c0-spm",
                "dJ",
                "i3",
                "i5",
                "i7",
                "i9",
                "iB",
                "l4",
                "nD",
                "nF",
            ]
            + ["s6", "s8", "sA", "sC"],
            19,
        ),
        (
            ["c0", "c0-spm", "dM", "i3", "iB", "l4", "nD", "nF", "rsrcK", "s6", "sC"],
            21,
        ),
        (["c0", "dT", "iJ", "l4", "nM", "nP", "sK"], 26),
        (["c0", "d1J", "s1H"], 51),
        (["c0", "d10", "sZ"], 33),
    ],
)
def test_max_id_is_one_past_the_highest_short_id(names, max_id):
    """`$538`'s max_id (#456): Kindle Previewer numbers its short ids (a
    letter, then up to six digits of 0-9 and A-Z without I, L, O, Q) from
    one counter, and writes the next number. Names outside Previewer's
    digits don't count: `content_1`, `img_0`, and `nL` (kfxlib's SHORT
    pattern accepts I, L, O and Q, so kfxlib calls `nL` short)."""
    from kfxgen.native_generator import _max_id

    assert (
        _max_id(names + ["content_1", "img_0", "nL", "resource/img_0", "$ion"])
        == max_id
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    "extra, keys",
    [
        ({}, (False, "0.9", "$318", "0.9", "$318")),
        (
            {"collapse": True, "spacing": ((1.8, "$318"), (5.4, "$318"))},
            (True, "5.4", "$318", "1.8", "$318"),
        ),
        (
            {"spacing": ((0.5, "$308"), (0.5, "$308"))},
            (False, "0.5", "$308", "0.5", "$308"),
        ),
        ({"spacing": ((0, "$318"), (0, "$318"))}, (False, "0", "$318", "0", "$318")),
    ],
)
def test_a_table_writes_its_collapse_and_spacing(tmp_path, extra, keys):
    """#850, as Previewer 4.0.6 writes them (P850): `$456` is the vertical
    spacing, `$457` the horizontal; the key order stays Previewer's."""
    block = _table_block([["a1", "b1"], ["a2", "b2"]])
    block["table"].update(extra)
    top, _ = _storyline(tmp_path, [{"text": "Before.", "spans": []}, block])
    table = top[2]
    got = (
        table["$150"],
        str(table["$456"]["$307"]),
        str(table["$456"]["$306"]),
        str(table["$457"]["$307"]),
        str(table["$457"]["$306"]),
    )
    assert got == keys
    assert [str(k) for k in table][:6] == [
        "$155",
        "$159",
        "$157",
        "$150",
        "$456",
        "$457",
    ]

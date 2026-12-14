"""Function size gate and ratchet (#838).

No function in plugin/ may pass ruff's PLR0915 limit of 50 statements,
except the ones listed in OVER_LIMIT, and those may only shrink. When one
shrinks, lower its number here so it cannot grow back.

ruff counts a nested function's statements in its parent as well as in
itself. ruff.toml's excludes apply, so vendor/ and kfxlib_minimal/ are not
checked.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = [pytest.mark.tier1, pytest.mark.unit]

ROOT = Path(__file__).resolve().parents[2]
LIMIT = 50

# "path::function name": statements, as ruff counted them on 2026-12-14.
OVER_LIMIT = {
    "plugin/kfxgen/converter.py::_assemble_chapters_by_coordinate": 162,
    "plugin/kfxgen/converter.py::_extract_blocks": 696,
    "plugin/kfxgen/converter.py::_math_elem": 57,
    "plugin/kfxgen/converter.py::_rebuild_contents_page": 79,
    "plugin/kfxgen/converter.py::_space_between": 97,
    "plugin/kfxgen/converter.py::_table_block": 74,
    "plugin/kfxgen/converter.py::_walk_element": 106,
    "plugin/kfxgen/converter.py::_walk_inline": 194,
    "plugin/kfxgen/converter.py::extract_chapters_from_oeb": 99,
    "plugin/kfxgen/converter.py::extract_images_from_oeb": 67,
    "plugin/kfxgen/inline_style.py::normalize_runs_with_anchors": 88,
    "plugin/kfxgen/kp_calibre_converter.py::convert_oeb": 67,
    "plugin/kfxgen/native_generator.py::_build_chapter_content": 1320,
    "plugin/kfxgen/native_generator.py::_build_position_data": 75,
    "plugin/kfxgen/native_generator.py::_emit_paragraph": 90,
    "plugin/kfxgen/native_generator.py::_emit_table_chunks": 71,
    "plugin/kfxgen/native_generator.py::_inline_picture_entry": 84,
    "plugin/kfxgen/native_generator.py::build_box_style_157": 54,
    "plugin/kfxgen/native_generator.py::build_fragment_259": 117,
    "plugin/kfxgen/native_generator.py::generate_full_book": 195,
}


def _counts():
    out = subprocess.run(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "plugin",
            "--select",
            "PLR0915",
            "--ignore-noqa",
            "--exit-zero",
            "--config",
            f"lint.pylint.max-statements={LIMIT}",
            "--output-format",
            "json",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    counts = {}
    for e in json.loads(out):
        path = Path(e["filename"]).resolve().relative_to(ROOT)
        line = (
            (ROOT / path)
            .read_text(encoding="utf-8")
            .splitlines()[e["location"]["row"] - 1]
        )
        name = re.search(r"def (\w+)", line).group(1)
        key = f"{path.as_posix()}::{name}"
        assert key not in counts, f"two over-limit functions named {key}"
        counts[key] = int(re.search(r"\((\d+) >", e["message"]).group(1))
    return counts


def test_function_size_ratchet():
    counts = _counts()
    problems = []
    for key, n in sorted(counts.items()):
        allowed = OVER_LIMIT.get(key)
        if allowed is None:
            problems.append(f"{key}: {n} statements, limit {LIMIT}; split it")
        elif n > allowed:
            problems.append(f"{key}: grew from {allowed} to {n} statements")
        elif n < allowed:
            problems.append(f"{key}: shrank to {n}; lower OVER_LIMIT to {n}")
    for key in sorted(OVER_LIMIT.keys() - counts.keys()):
        problems.append(
            f"{key}: not over {LIMIT} (split or renamed); remove it from OVER_LIMIT"
        )
    assert not problems, "\n".join(problems)

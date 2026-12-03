"""Book type (`cde_content_type`) and ASIN conversion options (#800).

Both options are off by default so output stays byte-identical to today's:
`cde_content_type` defaults to ``PDOC``, and an empty ASIN keeps kfxgen's
32-character digest. A supplied ASIN must be 10 characters of ``A-Z`` and
``0-9`` and is written to both ``ASIN`` and ``content_id``.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from kfxgen import converter as _conv
from kfxgen.native_generator import NativeKFXGenerator
from tests._kfx_introspect import by_type, load_fragments, val
from tests.unit.test_plugin_recommendations import plugin_module  # noqa: F401

pytestmark = pytest.mark.unit

_CHAPTERS = [
    {
        "title": "One",
        "text": "Body.",
        "blocks": [{"text": "Body.", "spans": []}],
    }
]


def _generate(tmp_path, name="book.kfx", **kw):
    out = tmp_path / name
    NativeKFXGenerator().generate_full_book(
        title="T",
        author="A",
        chapters=_CHAPTERS,
        output_path=str(out),
        **kw,
    )
    return out


def _title_metadata_dict(kfx_path):
    (meta,) = by_type(load_fragments(kfx_path), "$490")
    for section in val(meta)["$491"]:
        if str(section.get("$495")) == "kindle_title_metadata":
            return {str(f["$492"]): str(f["$307"]) for f in section["$258"]}
    return {}


def test_default_output_is_byte_identical_to_explicit_defaults(tmp_path):
    default_bytes = _generate(tmp_path, "default.kfx").read_bytes()
    explicit_none = _generate(
        tmp_path, "none.kfx", asin=None, cde_content_type="PDOC"
    ).read_bytes()
    explicit_empty = _generate(
        tmp_path, "empty.kfx", asin="", cde_content_type="PDOC"
    ).read_bytes()

    assert default_bytes == explicit_none == explicit_empty

    meta = _title_metadata_dict(tmp_path / "default.kfx")
    assert meta["cde_content_type"] == "PDOC"
    assert len(meta["ASIN"]) == 32
    assert meta["content_id"] == meta["ASIN"]


@pytest.mark.parametrize("asin", ["B08N5WRWNW", "0123456789", "ABCDEFGHIJ"])
def test_supplied_asin_and_ebok_are_written_to_metadata(tmp_path, asin):
    out = _generate(tmp_path, f"{asin}.kfx", asin=asin, cde_content_type="EBOK")
    meta = _title_metadata_dict(out)

    assert meta["cde_content_type"] == "EBOK"
    assert meta["ASIN"] == asin
    assert meta["content_id"] == asin


@pytest.mark.parametrize(
    "bad_asin",
    [
        "B08N5WRWN",  # 9 chars (too short)
        "B08N5WRWNW0",  # 11 chars (too long)
        "NRHEO70SKAG5UVR2SSWENJ42365REDE2",  # 32-char digest rejected as user input
        "b08n5wrwnw",  # lowercase
        "B08N5WRWNw",  # mixed case
        "B08N-WRWNW",  # hyphen
        "B08N 5WRWN",  # internal space
        " B08N5WRWN",  # leading space
        "B08N5WRWNW\n",  # trailing newline
        "B08N5WRWNÉ",  # non-ASCII letter
    ],
)
def test_invalid_asin_is_refused(tmp_path, bad_asin):
    with pytest.raises(ValueError, match="ASIN"):
        _generate(tmp_path, "bad.kfx", asin=bad_asin)


@pytest.mark.parametrize("bad_type", ["pdoc", "ebok", "BOOK", "", 123])
def test_invalid_book_type_is_refused(tmp_path, bad_type):
    with pytest.raises(ValueError, match="book type"):
        _generate(tmp_path, "bad_type.kfx", cde_content_type=bad_type)


def test_converter_resolves_book_identity_from_opts():
    assert _conv._book_identity_for(None) == ("PDOC", None)
    assert _conv._book_identity_for(SimpleNamespace()) == ("PDOC", None)
    assert _conv._book_identity_for(MagicMock()) == ("PDOC", None)
    assert _conv._book_identity_for(
        SimpleNamespace(kfxgen_book_type="default", kfxgen_asin="")
    ) == ("PDOC", None)
    assert _conv._book_identity_for(
        SimpleNamespace(kfxgen_book_type="PDOC", kfxgen_asin="")
    ) == ("PDOC", None)
    assert _conv._book_identity_for(
        SimpleNamespace(kfxgen_book_type="EBOK", kfxgen_asin="B08N5WRWNW")
    ) == ("EBOK", "B08N5WRWNW")


def test_converter_refuses_invalid_asin_in_opts():
    with pytest.raises(ValueError, match="ASIN"):
        _conv._book_identity_for(SimpleNamespace(kfxgen_asin="not-an-asin"))


def test_plugin_declares_book_type_and_asin_options(plugin_module):  # noqa: F811
    recs = {r.name: r for r in plugin_module.KFXGenOutputPlugin.options}

    book_type = recs["kfxgen_book_type"]
    assert book_type.recommended_value == "default"
    assert book_type.choices == ["default", "PDOC", "EBOK"]
    assert "grey cover" in book_type.help.lower()
    assert "online" in book_type.help.lower()

    asin = recs["kfxgen_asin"]
    assert asin.recommended_value == ""


def test_plugin_convert_fails_fast_on_invalid_asin(plugin_module, monkeypatch):  # noqa: F811
    plugin = plugin_module.KFXGenOutputPlugin()
    plugin.version = (0, 0, 0)
    monkeypatch.setattr(plugin, "_apply_prefs", lambda opts, log: None, raising=False)
    log = SimpleNamespace(info=lambda *a: None, warn=lambda *a: None)
    opts = SimpleNamespace(kfxgen_book_type="EBOK", kfxgen_asin="bad")

    with pytest.raises(ValueError, match="ASIN"):
        plugin.convert(None, "out.kfx", None, opts, log)


def test_plugin_exposes_gui_configuration_widget(plugin_module, monkeypatch):  # noqa: F811
    import sys
    import types

    calls = []

    class _FakeWidget:
        def __init__(self, *args):
            calls.append(args)

    mod = types.ModuleType("calibre_plugins.kfxgen.convert_widget")
    mod.KFXOutputWidget = _FakeWidget
    for name in ("calibre_plugins", "calibre_plugins.kfxgen"):
        monkeypatch.setitem(sys.modules, name, types.ModuleType(name))
    monkeypatch.setitem(sys.modules, "calibre_plugins.kfxgen.convert_widget", mod)

    plugin = plugin_module.KFXGenOutputPlugin()
    widget = plugin.gui_configuration_widget("parent", "get_opt", "get_help", "db", 1)
    assert isinstance(widget, _FakeWidget)
    assert calls == [("parent", "get_opt", "get_help", "db", 1)]


def test_customize_setting_sets_ebok_when_option_is_default(plugin_module, monkeypatch):  # noqa: F811
    from tests.unit.test_open_at_cover import _Log, _prefs

    _prefs(monkeypatch, book_type="EBOK")
    opts = SimpleNamespace(kfxgen_book_type="default")
    plugin_module.KFXGenOutputPlugin()._apply_prefs(opts, _Log())
    assert opts.kfxgen_book_type == "EBOK"


def test_explicit_pdoc_overrides_customize_ebok(plugin_module, monkeypatch):  # noqa: F811
    from tests.unit.test_open_at_cover import _Log, _prefs

    _prefs(monkeypatch, book_type="EBOK")
    opts = SimpleNamespace(kfxgen_book_type="PDOC")
    plugin_module.KFXGenOutputPlugin()._apply_prefs(opts, _Log())
    assert opts.kfxgen_book_type == "PDOC"


def test_customize_setting_pdoc_leaves_default_as_pdoc(plugin_module, monkeypatch):  # noqa: F811
    from tests.unit.test_open_at_cover import _Log, _prefs

    _prefs(monkeypatch, book_type="PDOC")
    opts = SimpleNamespace(kfxgen_book_type="default")
    plugin_module.KFXGenOutputPlugin()._apply_prefs(opts, _Log())
    assert opts.kfxgen_book_type == "PDOC"

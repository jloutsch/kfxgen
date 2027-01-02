"""A CSS number too large to use is read as unreadable, and a number Ion
can't write never reaches the writer (#867).

kfxgen's Ion writer raises on an infinite or NaN decimal, and the whole
book failed. A number of 400 digits is infinite as a float; one of 309
digits is finite but overflowed once kfxgen multiplied it (a padding in
em by its font size, a cell's % by the page width), or failed rounding.
The calibre end-to-end cases are in
tests/integration/test_calibre_numbers_too_large.py."""

from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st
from lxml import etree

from kfxgen import converter as _conv
from kfxgen import inline_style as _style
from kfxgen import native_generator as _gen
from kfxgen import page_scale as _scale
from kfxgen.kfxlib_minimal.ion import IonAnnotation, IonStruct, IS

pytestmark = pytest.mark.unit

HUGE = "9" * 400  # infinite as a float
BIG = "1" + "0" * 308  # 1e308: finite, overflows when doubled
OVER = "1000000001"  # just past MAX_NUMBER, 1e9


@pytest.mark.parametrize("text", [HUGE, BIG, OVER, "-" + OVER, "inf", "nan"])
def test_a_number_past_the_cap_is_none(text):
    assert _style.number(text) is None


@pytest.mark.parametrize(
    "text, n", [("1000000000", 1e9), ("-1000000000", -1e9), ("2.5", 2.5)]
)
def test_numbers_within_the_cap_read(text, n):
    assert _style.number(text) == n


@pytest.mark.parametrize("value", [BIG + "em", OVER + "px", OVER + "%"])
def test_a_length_past_the_cap_is_none(value):
    assert _style.parse_css_length(value) is None


@pytest.mark.parametrize("width", [HUGE, BIG, "nan"])
def test_a_border_side_too_wide_or_nan_is_not_drawn(width):
    # NaN went through before and was dropped later, in _apply_border
    # (spec[1] > 0); now it is dropped where it is read.
    none = ("none", "medium", "currentColor")
    side = ("solid", width, "black")
    assert _conv._css_border({"border-sides": (side, none, none, none)}) is None


@pytest.mark.parametrize("unit", ["%", "em", "px", "rem", "ex"])
@pytest.mark.parametrize("digits", [HUGE, BIG, OVER])
def test_a_font_size_past_the_cap_inherits(digits, unit):
    assert _conv._css_size_px(digits + unit, 16.0, lambda: 16.0) == 16.0


def test_a_font_size_that_multiplies_past_the_cap_inherits():
    # Within the cap as written, past it as px: nested sizes multiply.
    assert _conv._css_size_px("100000000em", 16.0, lambda: 16.0) == 16.0
    assert _conv._css_size_px("10000000em", 16.0, lambda: 16.0) == 1.6e8


@pytest.mark.parametrize("value", ["0px", "0em", "0%", "-2px"])
def test_a_font_size_of_zero_or_less_inherits(value):
    # Else a 150% child of a 0px parent is 0px, not 24 (QA, PR #868).
    assert _conv._css_size_px(value, 16.0, lambda: 16.0) == 16.0


class _Stylizer:
    def __init__(self, styles):
        self._styles = styles

    def style(self, elem):
        return self._styles.get(elem, {})


@pytest.mark.parametrize(
    "value", [HUGE, BIG, OVER, BIG + "em", HUGE + "%", "inf", "infinity", "nan"]
)
def test_a_line_height_past_the_cap_is_none(value):
    p = etree.Element("p")
    assert (
        _conv._line_height_factor(_Stylizer({p: {"line-height": value}}), p, {}) is None
    )


@pytest.mark.parametrize("value, factor", [("1.5", 1.5), ("2em", 2.0), ("normal", 1.2)])
def test_line_heights_read_as_before(value, factor):
    p = etree.Element("p")
    assert (
        _conv._line_height_factor(_Stylizer({p: {"line-height": value}}), p, {})
        == factor
    )


def _table(attrs=""):
    return etree.fromstring(f"<table {attrs}><tr><td>a</td></tr></table>")


@pytest.mark.parametrize(
    "value", [BIG + "em", HUGE + "px", OVER + "pt", "1px " + BIG + "px"]
)
def test_a_border_spacing_past_the_cap_is_the_default(value):
    assert _conv._table_spacing(_table(), {"border-spacing": value}) is None


@pytest.mark.parametrize("digits", [309, 400, 5000])
def test_a_cellspacing_past_the_cap_is_the_default(digits):
    # Before: OverflowError from int() * 0.45 at 309 and 400 digits, and
    # ValueError from int() past its 4,300-digit limit.
    assert _conv._table_spacing(_table(f'cellspacing="{"9" * digits}"'), {}) is None


def test_spacings_read_as_before():
    assert _conv._table_spacing(_table('cellspacing="10"'), {}) == ((4.5, "$318"),) * 2
    assert (
        _conv._table_spacing(_table(), {"border-spacing": "1em"})
        == ((1.0, "$308"),) * 2
    )


def _length(n):
    return IonStruct(IS("$307"), Decimal(n), IS("$306"), IS("$308"))


def test_the_last_check_drops_each_unwritable_number(caplog):
    style = IonStruct(
        IS("$48"),
        _length("Infinity"),
        IS("$49"),
        _length("1.5"),
        IS("$42"),
        Decimal("NaN"),
        IS("$16"),
        [IonStruct(IS("$50"), _length("-Infinity"), IS("$51"), _length("2"))],
    )
    fragments = [IonAnnotation([IS("$157")], style)]
    with caplog.at_level("WARNING", logger=_gen.__name__):
        assert _gen._drop_unwritable_numbers(fragments) is fragments
    assert "left out 3 infinite or NaN numbers" in caplog.text
    assert list(style) == [IS("$49"), IS("$16")]
    assert list(style[IS("$16")][0]) == [IS("$51")]


def test_the_last_check_keeps_a_book_with_none(caplog):
    style = IonStruct(IS("$48"), _length("0.5"), IS("$42"), Decimal("0"))
    with caplog.at_level("WARNING", logger=_gen.__name__):
        _gen._drop_unwritable_numbers([IonAnnotation([IS("$157")], style)])
    assert "left out" not in caplog.text
    assert list(style) == [IS("$48"), IS("$42")]


@pytest.mark.parametrize("key, dropped", [("font_size", 1), ("line_height", 2)])
def test_the_generator_writes_a_book_past_any_reader(tmp_path, caplog, key, dropped):
    # A value no reader caught: the last check leaves it out of the book.
    out = tmp_path / "b.kfx"
    block = {"text": "N1 words", "spans": [], "block_style": {key: float("inf")}}
    with caplog.at_level("WARNING", logger=_gen.__name__):
        _gen.NativeKFXGenerator().generate_full_book(
            "T",
            "A",
            [{"title": "C", "text": "x", "blocks": [block]}],
            output_path=str(out),
        )
    assert out.exists()
    assert f"left out {dropped} infinite or NaN numbers" in caplog.text


@pytest.mark.parametrize("width", [1e-30, 3e-23, 0.0004])
def test_a_table_width_that_is_zero_written_is_no_width(width):
    # 3.125 / 1e-32 needed more than 28 digits to round (#872).
    with _scale.page_width(_scale.HORIZONTAL_PT):
        got = _gen._padding_values({"left": 1.0, "right": 1.0}, width)
    assert got == _gen._padding_values({"left": 1.0, "right": 1.0}, None)


@pytest.mark.parametrize(
    "width, pct", [(0.001, "312500"), (0.0005, "625000"), (0.0007, "446428.571")]
)
def test_a_small_table_width_still_divides_the_padding(width, pct):
    # 0.0005 rounds to 0.001 at 3 places, so it is a width (QA, PR #873).
    with _scale.page_width(_scale.HORIZONTAL_PT):
        got = _gen._padding_values({"left": 1.0}, width)
    assert got["$53"]["$307"] == Decimal(pct)


@pytest.mark.parametrize("text", ["9" * 20, "9" * 400, OVER, "-" + OVER])
def test_a_list_number_past_the_cap_is_none(text):
    # A 20-digit start was written as an int kfxlib can't read back (#869).
    assert _conv._parse_int(text) is None


@pytest.mark.parametrize("text, n", [("1000000000", 10**9), ("-1000000000", -(10**9))])
def test_a_list_number_at_the_cap_reads(text, n):
    assert _conv._parse_int(text) == n


def test_a_list_number_past_the_cap_counts_as_absent():
    ol = etree.fromstring(
        f'<ol start="{"9" * 20}"><li>a</li><li value="{"9" * 20}">b</li><li>c</li></ol>'
    )
    assert list(_conv._list_ordinals(ol).values()) == [1, 2, 3]


DIGITS = 2**31 - 1  # the Oasis reads a decimal's digits as a 32-bit number (#406)


def _digits(d):
    return int("".join(map(str, d.as_tuple().digits)))


@pytest.mark.parametrize(
    "text, fitted",
    [
        ("62499999.9375", "62499999.9"),  # font-size: 999999999px (#871)
        ("833333000.0", "833333000"),
        ("312499999.6875", "312500000"),
        ("0.30000000000000004", "0.300000000"),
        ("2147483647.6", str(DIGITS)),
        ("3124999996.875", str(DIGITS)),  # past the digits with no places left
        ("8.09E+307", str(DIGITS)),
        ("0.21474836474", "0.2147483647"),  # exactly the most digits (QA on #876)
        ("-8.09E+307", str(-DIGITS)),
        ("-62499999.9375", "-62499999.9"),
        ("1.234567890123E-12", "1.234567890E-12"),  # not 0 (9 places would be)
    ],
)
def test_a_decimal_too_long_for_the_oasis_is_rounded_then_capped(text, fitted):
    got = _gen._fit_digits(Decimal(text))
    assert str(got) == fitted and _digits(got) <= DIGITS


@pytest.mark.parametrize(
    "text", ["0.5", "1.5", "-4474.5", "0.0001", "6.25E+7", "2147483647"]
)
def test_a_decimal_that_fits_is_kept(text):
    d = Decimal(text)
    assert _gen._fit_digits(d) is d


@given(st.decimals(allow_nan=False, allow_infinity=False))
def test_every_fitted_decimal_fits(d):
    got = _gen._fit_digits(d)
    assert _digits(got) <= DIGITS and got.as_tuple().exponent <= max(
        0, d.as_tuple().exponent
    )


def test_the_last_check_fits_each_long_decimal(caplog):
    style = IonStruct(
        IS("$16"),
        _length("62499999.9375"),
        IS("$49"),
        _length("1.5"),
        IS("$98"),
        [Decimal("8.09E+307"), Decimal("2")],
    )
    fragments = [IonAnnotation([IS("$157")], style)]
    with caplog.at_level("WARNING", logger=_gen.__name__):
        _gen._drop_unwritable_numbers(fragments)
    assert "rounded 2 numbers too long for the Oasis" in caplog.text
    assert style[IS("$16")][IS("$307")] == Decimal("62499999.9")
    assert style[IS("$49")][IS("$307")] == Decimal("1.5")
    assert style[IS("$98")] == [Decimal(DIGITS), Decimal("2")]


@pytest.mark.parametrize("bad", ["NaN", "Infinity"])
def test_the_last_check_leaves_a_bare_unwritable_number_in_a_list(bad):
    # Not fitted: NaN would raise, Infinity would become 2147483647 (QA on #876).
    items = [Decimal(bad), Decimal("2")]
    _gen._drop_unwritable_numbers(
        [IonAnnotation([IS("$157")], IonStruct(IS("$98"), items))]
    )
    assert str(items[0]) == bad and items[1] == 2


def test_a_decimal_of_thousands_of_digits_is_fitted():
    # int() refuses a string past 4,300 digits (QA on #876).
    assert _gen._fit_digits(Decimal("0." + "1" * 4400)) == Decimal("0.1111111111")

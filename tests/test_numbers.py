import pytest

from dash2pipe.numbers import parse_number


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("1.2M", 1_200_000.0),
        ("3.4K", 3400.0),
        ("AED 3,400", 3400.0),
        ("12%", 12.0),
        ("١٢٣", 123.0),
        ("1,234.5", 1234.5),
        ("1.2M AED", 1_200_000.0),
        ("-5.5", -5.5),
        ("2B", 2_000_000_000.0),
        ("n/a", None),
        ("", None),
        ("—", None),
    ],
)
def test_parse_number(raw, expected):
    assert parse_number(raw) == expected


def test_parse_number_never_crashes_on_odd_input():
    for raw in ["١٢٣٫٥", "1..2", "$", "1,,2", "M", "‏12", "12 million"]:
        parse_number(raw)  # must not raise

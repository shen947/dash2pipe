"""Parse the numbers a dashboard shows ("1.2M", "AED 3,400", "12%", Arabic-Indic digits)."""

from __future__ import annotations

import re

# Arabic-Indic (U+0660..) and Extended Arabic-Indic / Persian (U+06F0..) digits.
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_SEPARATORS = str.maketrans({"٬": ",", "٫": "."})
_MULT = {"k": 1e3, "m": 1e6, "b": 1e9}
_NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?|-?\.\d+")


def parse_number(raw: str) -> float | None:
    """Return the first number in ``raw`` as a float, or None if there is none.

    K / M / B suffixes are expanded; a trailing ``%`` is kept as the plain number
    (``"12%"`` -> ``12.0``). Currency symbols and thousands separators are ignored.
    """
    if not raw:
        return None
    text = raw.translate(_DIGITS).translate(_SEPARATORS)
    match = _NUMBER.search(text)
    if not match:
        return None
    try:
        value = float(match.group(0).replace(",", ""))
    except ValueError:
        return None
    rest = text[match.end():].lstrip()
    if rest and rest[0].lower() in _MULT and (len(rest) == 1 or not rest[1].isalpha()):
        value *= _MULT[rest[0].lower()]
    return value

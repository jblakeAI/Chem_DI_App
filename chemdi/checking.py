"""Answer parsing and checking. Pure Python (no Streamlit) so it can be unit-tested.

Students type answers in many formats: 5.66e24, 5.66E+24, 5.66 x 10^24,
5.66 × 10²⁴, 1,165.0, "0.153 mol". parse_number() turns all of these into a float.
"""
import math
import re

_SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
_SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")

_NUMBER = re.compile(
    r"""^\s*
    (?P<mant>[+-]?(?:\d+\.?\d*|\.\d+))
    \s*
    (?:
        [x×·*]+\s*10\s*(?:\^|\*\*)?\s*(?P<exp1>[+-]?\d+)
      | e\s*(?P<exp2>[+-]?\d+)
    )?
    \s*(?P<tail>[^\d]*)$""",
    re.X | re.I,
)


def _clean(text):
    """Normalise typed text: unicode superscripts/minus, thousands separators."""
    s = str(text).translate(_SUPERSCRIPTS).replace("−", "-").replace("–", "-")
    # remove thousands separators like 1,165.0 (but leave "0,153" alone)
    return re.sub(r"\b([1-9]\d{0,2}(?:,\d{3})+)\b", lambda m: m.group(1).replace(",", ""), s)


def parse_number(text):
    """Return a float, or None if the text cannot be read as a number.

    Trailing words such as units ("0.153 mol") are ignored.
    """
    if text is None:
        return None
    m = _NUMBER.match(_clean(text))
    if not m:
        return None
    value = float(m.group("mant"))
    exp = m.group("exp1") or m.group("exp2")
    if exp is not None:
        value *= 10 ** int(exp)
    return value


def count_sig_figs(text):
    """Number of significant figures in a typed number, or None if it cannot be read.

    Counts the digits of the mantissa, so 5.66 x 10^24 -> 3. Leading zeros never count
    (0.001519 -> 4); trailing zeros count after a decimal point (39.10 -> 4); trailing zeros
    of a whole number without a decimal point do not (1000 -> 1; write 1.000 x 10^3 or 1000. for 4).
    """
    if text is None:
        return None
    m = _NUMBER.match(_clean(text))
    if not m:
        return None
    mant = m.group("mant").lstrip("+-")
    digits = mant.replace(".", "").lstrip("0")
    if "." not in mant:
        digits = digits.rstrip("0")
    return len(digits) or 1


def check_numeric(user_text, answer, tolerance_pct):
    """Return 'correct', 'incorrect' or 'unreadable'.

    tolerance_pct is the allowed relative difference in percent;
    0 means an exact match (used for counts such as "2 mol O").
    """
    value = parse_number(user_text)
    if value is None:
        return "unreadable"
    if tolerance_pct == 0:
        ok = math.isclose(value, answer, rel_tol=1e-9, abs_tol=1e-12)
    else:
        ok = abs(value - answer) / abs(answer) * 100 <= tolerance_pct + 1e-9
    return "correct" if ok else "incorrect"


def _norm(text):
    return re.sub(r"\s+", "", str(text).translate(_SUBSCRIPTS)).lower()


def check_text(user_text, accepted):
    """Case/space-insensitive match against a list of accepted answers."""
    if not str(user_text).strip():
        return "unreadable"
    return "correct" if _norm(user_text) in {_norm(a) for a in accepted} else "incorrect"

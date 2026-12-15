"""Display helpers: turn plain-text chemistry into nicer text (H3PO4 -> H₃PO₄, 10^23 -> 10²³)."""
import re

_SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
_SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def pretty(text):
    # digits straight after a letter or ")" are subscripts: Cu(NO3)2, C12H22O11
    text = re.sub(r"(?<=[A-Za-z)])\d+", lambda m: m.group().translate(_SUB), text)
    # 10^23 / 10^-5 -> superscript
    text = re.sub(r"10\^(-?\d+)", lambda m: "10" + m.group(1).translate(_SUP), text)
    return text


def fmt_number(x):
    """6 significant figures; large/small values in '× 10^n' form."""
    s = f"{x:.6g}"
    if "e" in s:
        mant, exp = s.split("e")
        return f"{mant} × 10^{int(exp)}"
    return s

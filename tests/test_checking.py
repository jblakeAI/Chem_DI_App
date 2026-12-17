"""Run from the project root:  python tests/test_checking.py"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chemdi import content
from chemdi.checking import check_numeric, check_text, count_sig_figs, parse_number
from chemdi.formatting import fmt_number, format_sig, pretty


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-9)


def test_parse_formats():
    cases = {
        "0.153": 0.153, " 0.153 mol ": 0.153, "6.022e23": 6.022e23, "6.022E+23": 6.022e23,
        "6.022 x 10^23": 6.022e23, "6.022×10^23": 6.022e23, "6.022 × 10²³": 6.022e23,
        "1.777 x 10^-6": 1.777e-6, "4.55 × 10⁻⁵ g": 4.55e-5, "1,165.0": 1165.0,
        "5.66 * 10**24": 5.66e24, "-2": -2.0, ".5": 0.5,
    }
    for text, want in cases.items():
        assert close(parse_number(text), want), (text, parse_number(text), want)


def test_parse_rejects():
    for bad in ["", "abc", "0,153", "1 2", "mol"]:
        assert parse_number(bad) is None, bad


def test_tolerance():
    assert check_numeric("0.645", 0.645, 0.5) == "correct"
    assert check_numeric("0.64", 0.645, 0.5) == "incorrect"
    assert check_numeric("2", 2, 0) == "correct"
    assert check_numeric("2.1", 2, 0) == "incorrect"
    assert check_numeric("hello", 2, 0) == "unreadable"


def test_text():
    assert check_text("Ammonia", ["ammonia", "nh3"]) == "correct"
    assert check_text("NH₃", ["ammonia", "nh3"]) == "correct"
    assert check_text("ethanol", ["ammonia", "nh3"]) == "incorrect"
    assert check_text("  ", ["ammonia"]) == "unreadable"


def test_pretty():
    assert pretty("Cu(NO3)2") == "Cu(NO₃)₂"
    assert pretty("C12H22O11") == "C₁₂H₂₂O₁₁"
    assert pretty("6.022 × 10^23 atoms") == "6.022 × 10²³ atoms"
    assert pretty("Step 2: 12.3 g") == "Step 2: 12.3 g"
    assert fmt_number(5.66e24) == "5.66 × 10^24"
    assert fmt_number(0.645) == "0.645"


def test_count_sig_figs():
    cases = {"0.645": 3, "187.57": 5, "0.001519": 4, "5.66e24": 3, "5.66 x 10^24": 3, "5.66 × 10²⁴": 3,
             "39.10": 4, "39.1": 3, "0.0146": 3, "1,165.0": 5, "1000": 1, "1000.": 4, "0.153 mol": 3, "0": 1}
    for text, want in cases.items():
        assert count_sig_figs(text) == want, (text, count_sig_figs(text), want)
    assert count_sig_figs("abc") is None and count_sig_figs("") is None


def test_format_sig():
    assert format_sig(39.1, 4) == "39.10" and format_sig(0.001519, 4) == "0.001519"
    assert format_sig(5.66e24, 3) == "5.66 × 10^24" and format_sig(187.57, 5) == "187.57"
    assert format_sig(3) == "3"


def test_guided_blanks_declare_sig_figs():
    for q in content.questions_for_tier("fill_in"):
        for b, spec in q["blanks"].items():
            sf = spec.get("sig_figs")
            assert sf or spec.get("exact"), (q["id"], b)
            if sf:
                assert count_sig_figs(format_sig(spec["answer"], sf)) == sf, (q["id"], b)


def test_worked_example_matching():
    want = {"fill-01": 1, "fill-02": 2, "fill-03": 5, "fill-04": 6, "fill-05": 4, "fill-06": 7}
    for q in content.questions_for_tier("fill_in"):
        assert content.worked_example_for(q)[0] == want[q["id"]], q["id"]
    assert content.worked_example_for({"skills": ["molar_mass"], "worked_example": "we-6"})[0] == 6


def test_every_stated_answer_is_accepted():
    """Each question's own answer, typed the way the JSON stores it, must pass."""
    for q in content.load_questions():
        if q["type"] == "fill_in_steps":
            for b, spec in q["blanks"].items():
                assert check_numeric(str(spec["answer"]), spec["answer"], q["tolerance_pct"]) == "correct", (q["id"], b)
        elif q["type"] == "numeric":
            a = q["answer"]["value"]
            assert check_numeric(str(a), a, q["tolerance_pct"]) == "correct", q["id"]
        else:
            for a in q["answer"]["accepted"]:
                assert check_text(a, q["answer"]["accepted"]) == "correct", q["id"]


def test_worked_example_text_parses():
    for n in range(1, 8):
        assert len(content.worked_example_text(n)) > 200, n
    assert "acetic acid" in content.worked_example_text(1)
    assert "Example 2" not in content.worked_example_text(1)


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in tests:
        t()
        print("ok ", t.__name__)
    print(f"{len(tests)} tests passed")

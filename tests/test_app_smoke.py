"""Click-through test of the Streamlit app. Run from the project root:  python tests/test_app_smoke.py"""
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def fresh(stage=None):
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    if stage:
        at.sidebar.radio[0].set_value(stage).run()
    return at


def test_every_stage_renders():
    from chemdi.state import STAGES
    for s in STAGES:
        at = fresh(s)
        assert not at.exception, (s, at.exception)


def test_guided_renders_and_grades():
    """Blanks now live in a custom component (not drivable by AppTest), so test render + Python grading."""
    from chemdi import content
    from chemdi.stage_guided import grade
    at = fresh("3. Guided practice")
    assert not at.exception, at.exception
    qs = {q["id"]: q for q in content.questions_for_tier("fill_in")}
    ok = grade(qs["fill-01"], {"b1": "3", "b2": "6", "b3": "187.57"})
    assert set(ok.values()) == {"correct"}
    mixed = grade(qs["fill-02"], {"b1": "69.72", "b2": "0.5"})
    assert mixed == {"b1": "correct", "b2": "incorrect"}
    assert grade(qs["fill-05"], {"b5": "5.66 x 10^24"})["b5"] == "correct"
    assert grade(qs["fill-02"], {})["b1"] == "unreadable"  # empty blank


def test_independent_flow_and_reveal():
    at = fresh("4. Independent practice")
    at.text_input(key="easy-03_answer").input("2")
    at.button(key="check_easy-03").click().run()
    assert any(s.value == "Correct." for s in at.success)
    for _ in range(2):
        at.text_input(key="easy-02_answer").input("100")
        at.button(key="check_easy-02").click().run()
    assert any("Show answer" in e.label for e in at.expander)


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in tests:
        t()
        print("ok ", t.__name__)
    print(f"{len(tests)} tests passed")

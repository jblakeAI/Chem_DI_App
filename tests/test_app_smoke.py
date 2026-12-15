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


def test_guided_correct_and_wrong():
    at = fresh("3. Guided practice")
    # fill-01: blanks are 3, 6, 187.57 (first three text inputs)
    for key, val in (("fill-01_b1", "3"), ("fill-01_b2", "6"), ("fill-01_b3", "187.57")):
        at.text_input(key=key).input(val)
    at.button(key="check_fill-01").click().run()
    assert any("All blanks correct" in s.value for s in at.success)
    at.text_input(key="fill-02_b1").input("69.72")
    at.text_input(key="fill-02_b2").input("0.5")
    at.button(key="check_fill-02").click().run()
    assert any("try again" in e.value for e in at.error)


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

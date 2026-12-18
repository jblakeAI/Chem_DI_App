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
    assert len(at.tabs) == len(content.questions_for_tier("fill_in"))  # one tab per question
    qs = {q["id"]: q for q in content.questions_for_tier("fill_in")}
    ok = grade(qs["fill-01"], {"b1": "3", "b2": "6", "b3": "187.57"})
    assert set(ok.values()) == {"correct"}
    mixed = grade(qs["fill-02"], {"b1": "69.72", "b2": "0.5"})
    assert mixed == {"b1": "correct", "b2": "incorrect"}
    assert grade(qs["fill-05"], {"b5": "5.66 x 10^24"})["b5"] == "correct"
    assert grade(qs["fill-02"], {})["b1"] == "unreadable"  # empty blank


def test_guided_significant_figures():
    from chemdi import content
    from chemdi.formatting import format_sig
    from chemdi.stage_guided import grade, grade_detail
    qs = {q["id"]: q for q in content.questions_for_tier("fill_in")}
    # right value, wrong sig figs -> 'sigfig' (orange), with a too-few / too-many note
    res, notes = grade_detail(qs["fill-01"], {"b1": "3", "b2": "6", "b3": "187.6"})
    assert res["b3"] == "sigfig" and notes["b3"] == {"given": 4, "direction": "few", "final": True}
    res, notes = grade_detail(qs["fill-02"], {"b1": "69.72", "b2": "0.6450"})
    assert res["b2"] == "sigfig" and notes["b2"] == {"given": 4, "direction": "many", "final": True}
    # earlier steps: too FEW sig figs is flagged, extra digits are fine
    res, notes = grade_detail(qs["fill-02"], {"b1": "69.7", "b2": "0.645"})
    assert res["b1"] == "sigfig" and notes["b1"] == {"given": 3, "direction": "few", "final": False}
    assert grade(qs["fill-02"], {"b1": "69.720"})["b1"] == "correct"
    assert grade(qs["fill-05"], {"b3": "9.4100"})["b3"] == "correct"
    assert grade(qs["fill-05"], {"b3": "9.4"})["b3"] == "sigfig"
    assert grade(qs["fill-04"], {"b1": "39.1"})["b1"] == "sigfig"        # 4 sf required (39.10)
    assert grade(qs["fill-05"], {"b5": "5.660e24"})["b5"] == "sigfig"
    assert grade(qs["fill-05"], {"b5": "5.7e24"})["b5"] == "incorrect"   # off by more than 0.5%: red, not orange
    assert grade(qs["fill-01"], {"b1": "3.0"})["b1"] == "correct"        # counted number: no sig-fig rule
    # every stated answer, written with its own sig figs, is fully correct
    for q in qs.values():
        vals = {b: format_sig(s["answer"], s.get("sig_figs")) for b, s in q["blanks"].items()}
        assert set(grade(q, vals).values()) == {"correct"}, q["id"]


def test_remedial_prompt_threshold():
    """Orange flags on 4 questions: no remedial prompt; on 5: prompt with a (disabled) placeholder button."""
    from chemdi.stage_guided import REMEDIAL_THRESHOLD as T

    def run(n):
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
        at.session_state["progress"] = {
            f"fill-0{i}": {"attempts": 1, "correct": False, "results": {}, "checked": {}, "nonce": 1, "sf_flagged": True}
            for i in range(1, n + 1)}
        at.run()
        at.sidebar.radio[0].set_value("3. Guided practice").run()
        assert not at.exception, at.exception
        return at
    assert not any("review module" in w.value for w in run(T).warning)
    at = run(T + 1)
    assert any(f"{T + 1} of 6" in w.value for w in at.warning)


def test_guided_attempts_answers_and_example_link():
    """Empty and repeat checks are not wrong attempts; link after 1st wrong, answers after 2nd."""
    import json
    at = fresh("3. Guided practice")

    def check(values, nonce):
        at.session_state["guided_fill-02"] = {"nonce": nonce, "values": values}
        at.run()
        assert not at.exception, at.exception
        comp = [e for e in at.main if type(e).__name__ == "UnknownElement"][1]
        return at.session_state["progress"]["fill-02"], json.loads(comp.proto.json_args)["answers"]
    links = lambda: [b.label for b in at.button if (b.key or "").startswith("example_")]

    p, ans = check({"b1": "", "b2": ""}, 1)
    assert p["wrong_attempts"] == 0 and ans is None and not links()
    p, ans = check({"b1": "69.72", "b2": "0.5"}, 2)
    assert p["wrong_attempts"] == 1 and ans is None
    assert links() == ["Review Example 2: Converting the mass of an element to moles"]
    p, ans = check({"b1": "69.72", "b2": "0.5"}, 3)           # same answers again
    assert p["wrong_attempts"] == 1 and ans is None
    p, ans = check({"b1": "69.72", "b2": "0.6450"}, 4)        # orange counts as a wrong attempt
    assert p["wrong_attempts"] == 2 and ans == {"b1": "69.72", "b2": "0.645"}
    p, ans = check({"b1": "69.72", "b2": "0.645"}, 5)         # correct: nothing offered
    assert p["correct"] and ans is None and not links()


def tab_container(at):
    """The main page's tab container proto (its default_tab_index is the tab the browser opens on)."""
    for blk in at.main.children.values():
        try:
            if blk.proto.WhichOneof("type") == "tab_container":
                return blk.proto
        except (AttributeError, ValueError):
            pass


def test_example_link_navigation():
    at = fresh("3. Guided practice")
    at.session_state["progress"]["fill-05"] = {"attempts": 1, "correct": False, "results": {}, "checked": {},
                                               "nonce": 1, "wrong_attempts": 1}
    at.run()
    next(b for b in at.button if b.key == "example_fill-05").click().run()
    assert not at.exception, at.exception
    assert at.session_state["stage"] == "2. Worked examples" and at.session_state["example_focus"] == 4
    assert any("Back to guided Question 5" in b.label for b in at.button)
    assert not any("Continue to guided practice" in b.label for b in at.button)  # bottom button also returns to Q5
    for key in ("back_to_guided_top", "back_to_guided_bottom"):                  # either button returns to Question 5
        at.session_state["stage"] = "2. Worked examples"
        at.run()
        next(b for b in at.button if b.key == key).click().run()
        assert at.session_state["stage"] == "3. Guided practice" and not at.exception, key
        tabs = tab_container(at)
        assert tabs.tab_container.default_tab_index == 4, key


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

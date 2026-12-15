"""Stage 3 - Guided practice ("we do"): fill in the blanks inside a worked solution.

Each question is drawn by a small custom component (components/guided/index.html) so the
blanks sit inside the equation text. The component only collects what the student typed;
grading and progress stay here in Python.
"""
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from . import content, state
from .checking import check_numeric

_COMPONENT = components.declare_component(
    "guided_question", path=str(Path(__file__).parent / "components" / "guided")
)


def _groups(steps):
    """[(title or None, [templates])]: a titled step starts a group, untitled steps join the previous one."""
    groups = []
    for s in steps:
        if s.get("title") or not groups:
            groups.append((s.get("title"), []))
        groups[-1][1].append(s["template"])
    return groups


def _is_wide(spec):
    a = abs(spec["answer"])
    return a >= 1e5 or 0 < a < 1e-3


def _spec(q):
    """What the browser needs to draw the question. Answers are NOT included."""
    return {
        "prompt": q["prompt"],
        "given": [f"{k} = {v}" for k, v in q.get("given_constants", {}).items()],
        "groups": [{"title": t, "lines": lines} for t, lines in _groups(q["steps"])],
        "wide": {b: _is_wide(s) for b, s in q["blanks"].items()},
    }


def grade(q, values):
    """{blank: 'correct' | 'incorrect' | 'unreadable'} for the typed values {blank: text}."""
    return {
        b: check_numeric(values.get(b, ""), spec["answer"], q["tolerance_pct"])
        for b, spec in q["blanks"].items()
    }


def _question(i, q):
    qid = q["id"]
    prog = state.get(qid)
    show_answers = bool(prog) and not prog["correct"] and prog["attempts"] >= 2
    value = _COMPONENT(
        spec=_spec(q),
        number=i,
        results=prog["results"] if prog else None,
        checked=prog["checked"] if prog else None,
        initial=prog["checked"] if prog else {},
        answers={b: s["answer"] for b, s in q["blanks"].items()} if show_answers else None,
        key=f"guided_{qid}",
        default=None,
    )
    # the component keeps returning its last value, so act only on a new Check click
    if value and value["nonce"] != (prog or {}).get("nonce"):
        results = grade(q, value["values"])
        state.record(
            qid, all(r == "correct" for r in results.values()),
            results=results, checked=value["values"], nonce=value["nonce"],
        )
        st.rerun()


def render():
    st.header("Guided practice")
    st.markdown(
        "**Instructions: Fill each yellow box to complete the solution, then press Check (or Enter).**")
    st.badge("Answers within about 0.5% are accepted. Scientific notation works: 5.66e24 or 5.66 x 10^24.", icon=":material/note_alt:", color="orange")
    for i, q in enumerate(content.questions_for_tier("fill_in"), start=1):
        _question(i, q)
    st.divider()
    state.continue_button("Continue to independent practice", state.STAGES[3])
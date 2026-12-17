"""Session state: which stage the student is on and what they have answered."""
import streamlit as st

STAGES = [
    "1. Learn",
    "2. Worked examples",
    "3. Guided practice",
    "4. Independent practice",
]


def init():
    st.session_state.setdefault("stage", STAGES[0])
    st.session_state.setdefault("progress", {})  # question id -> {"attempts": n, "correct": bool, ...}


def go(stage):
    """Button callback: jump to another stage."""
    st.session_state["stage"] = stage


def advance(stage):
    """Continue-button callback: start the next stage fresh (no remembered tab)."""
    for key in ("example_focus", "guided_focus"):
        st.session_state.pop(key, None)
    go(stage)


def continue_button(label, next_stage):
    st.button(label, type="primary", on_click=advance, args=(next_stage,))


def open_example(n, back_to):
    """Button callback: open worked example n, remembering which guided question to return to."""
    st.session_state["example_focus"] = n
    st.session_state["guided_focus"] = back_to
    go(STAGES[1])


def back_to_guided():
    """Button callback: return to the guided question the student came from."""
    st.session_state.pop("example_focus", None)
    go(STAGES[2])


def record(qid, correct, **extra):
    prev = st.session_state["progress"].get(qid, {"attempts": 0})
    st.session_state["progress"][qid] = {"attempts": prev["attempts"] + 1, "correct": correct, **extra}


def get(qid):
    return st.session_state["progress"].get(qid)


def n_correct(question_ids):
    prog = st.session_state["progress"]
    return sum(1 for q in question_ids if prog.get(q, {}).get("correct"))

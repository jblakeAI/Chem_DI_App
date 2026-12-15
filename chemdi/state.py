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


def continue_button(label, next_stage):
    st.button(label, type="primary", on_click=go, args=(next_stage,))


def record(qid, correct, **extra):
    prev = st.session_state["progress"].get(qid, {"attempts": 0})
    st.session_state["progress"][qid] = {"attempts": prev["attempts"] + 1, "correct": correct, **extra}


def get(qid):
    return st.session_state["progress"].get(qid)


def n_correct(question_ids):
    prog = st.session_state["progress"]
    return sum(1 for q in question_ids if prog.get(q, {}).get("correct"))

"""Learn Chemistry App: Direct Instruction flow for the mole concept.

Run:  streamlit run app.py
Flow: Learn (model) -> Worked examples (model) -> Guided practice (we do) -> Independent practice (you do)
"""
import streamlit as st

from chemdi import content, state, stage_examples, stage_guided, stage_independent, stage_learn

st.set_page_config(page_title="Learn Chemistry", page_icon="🧪", layout="centered")
state.init()

STAGE_VIEWS = {
    state.STAGES[0]: stage_learn.render,
    state.STAGES[1]: stage_examples.render,
    state.STAGES[2]: stage_guided.render,
    state.STAGES[3]: stage_independent.render,
}

with st.sidebar:
    st.title("🧪 The Mole")
    st.radio("Lesson stages", state.STAGES, key="stage")
    st.divider()
    guided = [q["id"] for q in content.questions_for_tier("fill_in")]
    indep = [q["id"] for t in ("easy", "medium", "hard") for q in content.questions_for_tier(t)]
    st.caption("Progress")
    st.write(f"Guided: {state.n_correct(guided)} / {len(guided)}")
    st.write(f"Independent: {state.n_correct(indep)} / {len(indep)}")

STAGE_VIEWS[st.session_state["stage"]]()

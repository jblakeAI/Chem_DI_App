"""Stage 4 - Independent practice ("you do"): tiered questions, no steps given."""
import streamlit as st

from . import content, state
from .checking import check_numeric, check_text
from .formatting import fmt_number, pretty

TIERS = [
    ("easy", "Easy", "Molar mass, and basic conversions with elements and simple compounds."),
    ("medium", "Medium", "Unit changes (mg, g, kg) and more complex compounds."),
    ("hard", "Hard", "Word problems, several conversions in one question, scientific notation."),
]
FORMAT_TIP = "Could not read that as a number. Examples: 0.153, 1.26e23, 1.26 x 10^23."


def _question(i, q):
    qid = q["id"]
    with st.container(border=True):
        st.markdown(f"**Question {i}.** {pretty(q['prompt'])}")
        ans = q["answer"]
        is_text = q["type"] == "short_text"
        unit = None if is_text else ans.get("unit")
        label = "Your answer" + (f" (unit: {pretty(unit)})" if unit else "")
        user = st.text_input(label, key=f"{qid}_answer")

        if st.button("Check", key=f"check_{qid}"):
            if is_text:
                result = check_text(user, ans["accepted"])
            else:
                result = check_numeric(user, ans["value"], q["tolerance_pct"])
            state.record(qid, result == "correct", result=result)

        prog = state.get(qid)
        if not prog:
            return
        if prog["correct"]:
            st.success("Correct.")
        elif prog["result"] == "unreadable":
            st.warning("Type an answer." if is_text else FORMAT_TIP)
        else:
            st.error("Not quite. Check your molar mass and your unit conversions, then try again.")
            if prog["attempts"] >= 2:
                with st.expander("Show answer"):
                    shown = ans["value"] if is_text else fmt_number(ans["value"])
                    st.markdown(pretty(f"{shown} {unit or ''}"))


def render():
    st.header("Independent practice")
    st.caption("You do: no steps given. Answers within the stated tolerance (usually 0.5%) are accepted.")
    tabs = st.tabs([label for _, label, _ in TIERS])
    for tab, (tier, label, blurb) in zip(tabs, TIERS):
        with tab:
            st.caption(blurb)
            for i, q in enumerate(content.questions_for_tier(tier), start=1):
                _question(i, q)

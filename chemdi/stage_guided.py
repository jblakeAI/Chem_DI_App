"""Stage 3 - Guided practice ("we do"): fill in the blanks of a worked solution."""
import re

import streamlit as st

from . import content, state
from .checking import check_numeric
from .formatting import fmt_number, pretty

PLACEHOLDER = re.compile(r"\{(b\d+)\}")


def _blank_order(question):
    """Blank ids in the order they appear in the steps -> {id: display number}."""
    text = " ".join(s["template"] for s in question["steps"])
    ids = list(dict.fromkeys(PLACEHOLDER.findall(text)))
    return {b: n for n, b in enumerate(ids, start=1)}


def _question(i, q):
    qid = q["id"]
    numbering = _blank_order(q)
    with st.container(border=True):
        st.markdown(f"**Question {i}.** {pretty(q['prompt'])}")
        if q.get("given_constants"):
            given = ", ".join(f"{k} = {v}" for k, v in q["given_constants"].items())
            st.caption(f"Given: {given}")

        for step in q["steps"]:
            if step.get("title"):
                st.markdown(f"**{step['title']}**")
            line = PLACEHOLDER.sub(lambda m: f"**[{numbering[m.group(1)]}]**", step["template"])
            st.markdown(pretty(line))

        cols = st.columns(min(3, len(numbering)))
        for blank, n in numbering.items():
            unit = q["blanks"][blank].get("unit")
            label = f"[{n}]" + (f" ({unit})" if unit else "")
            cols[(n - 1) % len(cols)].text_input(label, key=f"{qid}_{blank}")

        if st.button("Check", key=f"check_{qid}"):
            results = {
                b: check_numeric(st.session_state[f"{qid}_{b}"], spec["answer"], q["tolerance_pct"])
                for b, spec in q["blanks"].items()
            }
            state.record(qid, all(r == "correct" for r in results.values()), results=results)

        prog = state.get(qid)
        if prog:
            marks = {"correct": "✅", "incorrect": "❌", "unreadable": "⚠️"}
            line = "  ".join(f"{marks[prog['results'][b]]} [{n}]" for b, n in numbering.items())
            st.markdown(line)
            if prog["correct"]:
                st.success("All blanks correct.")
            else:
                if "unreadable" in prog["results"].values():
                    st.warning("⚠️ = could not read that as a number. Examples: 0.645, 5.66e24, 5.66 x 10^24.")
                else:
                    st.error("Check the ❌ blanks and try again.")
                if prog["attempts"] >= 2:
                    with st.expander("Show answers"):
                        for b, n in numbering.items():
                            spec = q["blanks"][b]
                            st.markdown(pretty(f"[{n}] = {fmt_number(spec['answer'])} {spec.get('unit', '')}"))


def render():
    st.header("Guided practice")
    st.caption("We do: complete the steps of each solution. Answers within about 0.5% are accepted, so small rounding differences are fine.")
    questions = content.questions_for_tier("fill_in")
    for i, q in enumerate(questions, start=1):
        _question(i, q)
    st.divider()
    state.continue_button("Continue to independent practice", state.STAGES[3])

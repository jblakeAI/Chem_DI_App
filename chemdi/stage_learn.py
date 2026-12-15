"""Stage 1 - Model: lesson text."""
import pandas as pd
import streamlit as st

from . import content, state


def render():
    lesson = content.load_lesson()
    st.header(lesson["title"])
    st.caption("Model: read how it works before you try it.")

    st.markdown("**By the end of this lesson you can:**")
    for obj in lesson["objectives"]:
        st.markdown(f"- {obj}")

    for section in lesson["sections"]:
        st.subheader(section["title"])
        st.markdown(section["body_md"])
        if "table" in section:
            t = section["table"]
            st.dataframe(pd.DataFrame(t["rows"], columns=t["columns"]), hide_index=True, width="stretch")
        if "resource" in section:
            st.link_button(section["resource"]["label"], section["resource"]["url"])

    st.divider()
    state.continue_button("Continue to worked examples", state.STAGES[1])

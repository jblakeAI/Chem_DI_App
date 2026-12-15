"""Stage 2 - Model: worked examples (PNG slides, with the text version as fallback)."""
import streamlit as st

from . import content, state


def render():
    st.title("Worked examples")
    st.badge("Follow the steps in each example to learn how to solve similar problems.")

    examples = content.load_lesson()["worked_examples"]
    tabs = st.tabs([f"Example {i}" for i in range(1, len(examples) + 1)])
    for n, (tab, ex) in enumerate(zip(tabs, examples), start=1):
        with tab:
            image = content.worked_example_image(n)
            text = content.worked_example_text(n)
            if image:
                st.image(str(image), width="stretch")
                with st.expander("Text version"):
                    st.markdown(text)
            else:
                st.subheader(ex["title"])
                st.info(f"Slide image not added yet (assets/worked_example_{n}.png). Showing the text version.")
                st.markdown(text)

    st.divider()
    state.continue_button("Continue to guided practice", state.STAGES[2])

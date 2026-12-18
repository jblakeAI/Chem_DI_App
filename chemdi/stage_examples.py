"""Stage 2 - Model: worked examples (PNG slides, with the text version as fallback)."""
import inspect

import streamlit as st

from . import content, state


_TABS_HAVE_DEFAULT = "default" in inspect.signature(st.tabs).parameters


def render():
    st.header("Worked examples")
    st.caption("Model: follow each example from the problem to the answer.")
    back = st.session_state.get("guided_focus")
    if back:
        st.button(f"Back to guided Question {back}", key="back_to_guided_top", icon=":material/arrow_back:",
                  on_click=state.back_to_guided)

    examples = content.load_lesson()["worked_examples"]
    focus = st.session_state.get("example_focus")  # set when a guided question links here
    opts = {"default": f"Example {focus}"} if focus and _TABS_HAVE_DEFAULT else {}
    tabs = st.tabs([f"Example {i}" for i in range(1, len(examples) + 1)], **opts)
    for n, (tab, ex) in enumerate(zip(tabs, examples), start=1):
        with tab:
            st.subheader(ex["title"])
            image = content.worked_example_image(n)
            text = content.worked_example_text(n)
            if image:
                st.image(str(image), width="stretch")
                with st.expander("Text version"):
                    st.markdown(text)
            else:
                st.info(f"Slide image not added yet (assets/worked_example_{n}.png). Showing the text version.")
                st.markdown(text)

    st.divider()
    if back:  # arrived from a guided question: the bottom button returns to it too, not to Question 1
        st.button(f"Back to guided Question {back}", key="back_to_guided_bottom", type="primary",
                  icon=":material/arrow_back:", on_click=state.back_to_guided)
    else:
        state.continue_button("Continue to guided practice", state.STAGES[2])

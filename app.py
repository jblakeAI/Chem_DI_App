"""Learn Chemistry App - skeleton (hello world).

Run:  streamlit run app.py
"""
import json
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
lesson = json.loads((ROOT / "content" / "lesson.json").read_text(encoding="utf-8"))

st.set_page_config(page_title="Learn Chemistry", page_icon="🧪")
st.title("Hello, Chemistry! 🧪")
st.write("The app skeleton is running.")
st.caption(f"Content check: loaded lesson '{lesson['title']}' "
           f"with {len(lesson['sections'])} sections and "
           f"{len(lesson['worked_examples'])} worked examples.")

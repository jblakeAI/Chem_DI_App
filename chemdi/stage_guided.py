"""Stage 3 - Guided practice ("we do"): fill in the blanks inside a worked solution.

Each question is drawn by a small custom component (components/guided/index.html) so the
blanks sit inside the equation text. The component only collects what the student typed;
grading and progress stay here in Python.
"""
import inspect
import re
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from . import content, state
from .checking import check_numeric, count_sig_figs
from .formatting import format_sig

_COMPONENT = components.declare_component(
    "guided_question", path=str(Path(__file__).parent / "components" / "guided")
)

# Remedial module: set to its URL (or page) once it exists; None shows a disabled "coming soon" button.
SIGFIG_MODULE_URL = None
# Show the remedial prompt when MORE than this many guided questions have been flagged for sig figs.
REMEDIAL_THRESHOLD = 2
# A "wrong attempt" is a Check with at least one red or orange box (empty boxes and repeat checks don't count).
EXAMPLE_LINK_AFTER_WRONG = 1   # offer a link to the matching worked example after this many wrong attempts
SHOW_ANSWERS_AFTER_WRONG = 2   # offer "Show answers" after this many wrong attempts
_TABS_HAVE_DEFAULT = "default" in inspect.signature(st.tabs).parameters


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


def final_blank(q):
    """The blank holding the question's final answer: the last placeholder in the worked solution."""
    return re.findall(r"\{(b\d+)\}", " ".join(s["template"] for s in q["steps"]))[-1]


def grade_detail(q, values):
    """Grade typed values {blank: text}.

    Returns (results, notes). results[blank] is 'correct', 'incorrect', 'unreadable', or 'sigfig'
    (value within tolerance but the wrong number of significant figures).

    Significant figures: the FINAL answer must have exactly the required number. Earlier steps only
    need at least that many (too few would change the final answer through rounding; extra digits
    are harmless). Blanks with no `sig_figs` (exact counts) are only checked for value.
    notes[blank] = {"given": n, "direction": "few" | "many", "final": bool} for each 'sigfig' blank.
    """
    results, notes = {}, {}
    last = final_blank(q)
    for b, spec in q["blanks"].items():
        text = values.get(b, "")
        r = check_numeric(text, spec["answer"], q["tolerance_pct"])
        need = spec.get("sig_figs")
        if r == "correct" and need is not None:
            given = count_sig_figs(text)
            if given < need or (b == last and given > need):
                r = "sigfig"
                notes[b] = {"given": given, "direction": "few" if given < need else "many", "final": b == last}
        results[b] = r
    return results, notes


def grade(q, values):
    """{blank: 'correct' | 'incorrect' | 'unreadable' | 'sigfig'} for the typed values {blank: text}."""
    return grade_detail(q, values)[0]


@st.dialog("Significant figure rules: quick guide", width="large")
def _sigfig_guide():
    st.markdown(content.load_sigfig_guide())


def _remedial_prompt(n_flagged, total):
    """Shown once more than REMEDIAL_THRESHOLD questions have had significant-figure errors."""
    if n_flagged <= REMEDIAL_THRESHOLD:
        return
    st.warning(
        f"Significant-figure errors showed up on {n_flagged} of {total} guided questions. "
        "Work through the significant figures review module (lesson and questions) before moving on.",
        icon=":material/school:",
    )
    st.link_button(
        "Significant figures review module" + ("" if SIGFIG_MODULE_URL else " (coming soon)"),
        SIGFIG_MODULE_URL or "#",
        disabled=SIGFIG_MODULE_URL is None,
        icon=":material/menu_book:",
    )


def _question(i, q):
    qid = q["id"]
    prog = state.get(qid)
    wrong = (prog or {}).get("wrong_attempts", 0)
    show_answers = bool(prog) and not prog["correct"] and wrong >= SHOW_ANSWERS_AFTER_WRONG
    value = _COMPONENT(
        spec=_spec(q),
        number=i,
        results=prog["results"] if prog else None,
        notes=prog.get("notes") if prog else None,
        checked=prog["checked"] if prog else None,
        initial=prog["checked"] if prog else {},
        answers={b: format_sig(s["answer"], s.get("sig_figs")) for b, s in q["blanks"].items()} if show_answers else None,
        key=f"guided_{qid}",
        default=None,
    )
    # the component keeps returning its last value, so act only on a new Check click
    if value and value["nonce"] != (prog or {}).get("nonce"):
        results, notes = grade_detail(q, value["values"])
        flagged = "sigfig" in results.values() or bool(prog and prog.get("sf_flagged"))  # sticky
        had_error = any(r in ("incorrect", "sigfig") for r in results.values())
        repeat = value["values"] == (prog or {}).get("checked")  # same answers checked again: not a new attempt
        state.record(
            qid, all(r == "correct" for r in results.values()),
            results=results, notes=notes, checked=value["values"], nonce=value["nonce"], sf_flagged=flagged,
            wrong_attempts=wrong + (1 if had_error and not repeat else 0),
        )
        st.rerun()
    if prog and not prog["correct"] and wrong >= EXAMPLE_LINK_AFTER_WRONG:
        n, ex = content.worked_example_for(q)
        st.button(f"Review Example {n}: {ex['title']}", key=f"example_{qid}", icon=":material/school:",
                  on_click=state.open_example, args=(n, i))
    if prog and "sigfig" in prog["results"].values():
        if st.button("Significant figure rules quick guide", key=f"sfguide_{qid}", icon=":material/menu_book:"):
            _sigfig_guide()


# Only this stage is widened (set_page_config is global, so override the container width with CSS).
WIDE_CSS = """
<style>
[data-testid="stMainBlockContainer"], .block-container {max-width: min(1400px, 97vw) !important;}
</style>
"""


def render():
    st.header("Guided practice")
    st.markdown(
        "**Instructions: Fill each :yellow-background[yellow] box to complete the solution, then press Check (or Enter).**"
    )
    st.badge("Answers within about 0.5% are accepted. The final answer needs the correct number of significant figures.", icon=":material/note_alt:")
    st.badge("Scientific notation works: 8.69e24 or 8.69 x 10^24.", icon=":material/calculate:", color="orange")
    st.markdown(WIDE_CSS, unsafe_allow_html=True)
    questions = content.questions_for_tier("fill_in")
    done = state.n_correct([q["id"] for q in questions])
    st.progress(done / len(questions), text=f"{done} of {len(questions)} complete ({done / len(questions):.0%})")
    _remedial_prompt(sum(bool((state.get(q["id"]) or {}).get("sf_flagged")) for q in questions), len(questions))
    # All tabs stay mounted, so typed answers are kept when moving between questions.
    # Labels are static on purpose: changing a tab label makes Streamlit jump back to the first tab.
    focus = st.session_state.get("guided_focus")  # set when returning from a worked example
    opts = {"default": f"Question {focus}"} if focus and _TABS_HAVE_DEFAULT else {}
    tabs = st.tabs([f"Question {i}" for i in range(1, len(questions) + 1)], **opts)
    for i, (tab, q) in enumerate(zip(tabs, questions), start=1):
        with tab:
            _question(i, q)
    st.divider()
    state.continue_button("Continue to independent practice", state.STAGES[3])

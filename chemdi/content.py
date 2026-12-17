"""Load lesson content from /content. No Streamlit imports, so it is easy to test.

Files are tiny, so they are re-read on every run: edit a JSON file, refresh the
browser, and the change shows up.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
ASSETS = ROOT / "assets"


def load_lesson():
    return json.loads((CONTENT / "lesson.json").read_text(encoding="utf-8"))


def load_questions():
    return json.loads((CONTENT / "questions.json").read_text(encoding="utf-8"))["questions"]


def questions_for_tier(tier):
    return [q for q in load_questions() if q["tier"] == tier]


def worked_example_image(n):
    """Path to assets/worked_example_N.png, or None if it has not been added yet."""
    path = ASSETS / f"worked_example_{n}.png"
    return path if path.exists() else None


def worked_example_text(n):
    """Markdown body of 'Example N' from content/worked_examples.md (fallback / text version)."""
    text = (CONTENT / "worked_examples.md").read_text(encoding="utf-8")
    pattern = rf"^## Example {n}\..*?\n(.*?)(?=^---\s*$|^## Example |\Z)"
    m = re.search(pattern, text, flags=re.S | re.M)
    return m.group(1).strip() if m else ""


def load_sigfig_guide():
    """Markdown of the significant-figure quick guide (content/sigfig_guide.md), or a placeholder."""
    path = CONTENT / "sigfig_guide.md"
    return path.read_text(encoding="utf-8") if path.exists() else "*Significant figure guide coming soon.*"


def worked_example_for(q):
    """(number, example) of the worked example that best matches question q.

    Uses q["worked_example"] (an example id such as "we-5") when set; otherwise the example whose
    `skills` overlap the question's skills most, with the fewest extra skills on ties.
    """
    examples = load_lesson()["worked_examples"]
    for n, ex in enumerate(examples, start=1):
        if ex["id"] == q.get("worked_example"):
            return n, ex
    want = set(q["skills"])
    best = max(
        enumerate(examples, start=1),
        key=lambda t: (len(want & set(t[1]["skills"])), -len(set(t[1]["skills"]) - want), -t[0]),
    )
    return best

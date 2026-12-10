# Learn Chemistry App

Adaptive tutoring prototype for the mole concept (Direct Instruction + adaptive questioning).

## Run locally (Windows PowerShell)
```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Validate content
```
python tools/validate_content.py
```

## Layout
- `app.py` - Streamlit entry point
- `content/` - lesson, questions, atomic masses, worked examples (kept separate from app logic)
- `tools/` - content validator
- `assets/` - worked-example images (`worked_example_N.png`)

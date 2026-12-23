# medicAId

A chatbot that answers health questions using only trusted medical documents (RAG).
It is a demonstration: no real patients.

- Design and phases: `docs/superpowers/specs/2026-12-23-base-unica-design.md` (in Portuguese)
- Current state: phase 1 done (the app works, knee topic only). Next: phase 2.

## Commands

```bash
pip install -r requirements-dev.txt
python -m pytest                 # no key or network needed
python -m scripts.ingest         # after changing documents or the search model
streamlit run app.py
```

## Rules

- A missed emergency is worse than a false alarm.
- Answers come only from the documents. Never add medical facts to prompts or code.
- Copy documents exactly as published. Never merge or rewrite them with AI.
- MedlinePlus topic summaries are the only approved source. Its encyclopedia (A.D.A.M.) is not.
- If the AI service fails, show the problem. Never save or present a failure as an answer.
- Importing a module must not need a key, use the network or create files.
- Write the test first. Tests use the fakes in `tests/conftest.py`, never a real model.
- Direct dependencies only in `requirements.txt`, with exact versions.
- `.gitignore` blocks everything by default: new top-level files must be allowed there.

## Where things are

| File | Purpose |
|---|---|
| `app.py` | Streamlit interface |
| `src/config.py` | All settings and model names |
| `src/errors.py` | Technical errors to clear messages |
| `src/graph.py` | Order of the steps |
| `src/agents/` | Classify the question, write the answer |
| `src/tools/` | Models, search index, history |
| `scripts/ingest.py` | Builds the search index |
| `data/knowledge_base/` | Medical documents |

# medicAId

A chatbot that answers health questions using only trusted medical documents (RAG).
It is a demonstration: no real patients.

- Design and phases: `docs/superpowers/specs/2026-12-23-base-unica-design.md` (in Portuguese)
- Current state: phases 1 and 2 done. 30 documents on 10 topics, but the app still only
  answers about the knee. Next: phase 3 (emergencies, all topics, "I don't know").

## Commands

```bash
pip install -r requirements-dev.txt
python -m pytest                 # no key or network needed
python -m scripts.collect        # download the summaries listed in data/topics.yaml
python -m scripts.ingest         # after changing documents or the search model
streamlit run app.py
```

## Rules

- A missed emergency is worse than a false alarm.
- Answers come only from the documents. Never add medical facts to prompts or code.
- Copy documents exactly as published. Never merge, rewrite or edit them by hand or with AI:
  change `data/topics.yaml` and run the collect script.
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
| `src/knowledge/documents.py` | Format of the medical documents |
| `scripts/collect.py` | Downloads the documents |
| `scripts/ingest.py` | Builds the search index |
| `data/topics.yaml` | Which summaries each topic uses |
| `data/knowledge_base/` | Medical documents |
| `data/evaluation/questions.yaml` | Questions used to measure quality |

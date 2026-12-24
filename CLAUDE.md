# medicAId

A chatbot that answers health questions using only trusted medical documents (RAG).
It is a demonstration: no real patients.

- Design and phases: `docs/superpowers/specs/2026-12-23-base-unica-design.md` (in Portuguese)
- Current state: the 5 phases are done. All goals met with Gemini (`docs/evaluation/`).
  Next: more topics in small batches, always with new test questions.

## Commands

```bash
pip install -r requirements-dev.txt
python -m pytest                 # no key or network needed
python -m scripts.collect        # download the summaries listed in data/topics.yaml
python -m scripts.ingest         # after changing documents or the search model
python -m scripts.evaluate       # 50 questions to the real AI: about 100 requests of the quota
streamlit run app.py
```

## Rules

- A missed emergency is worse than a false alarm.
- The warning list runs before any AI and must never depend on it. Every rule names its source page.
- Messages for emergencies, "I don't know" and refusals are fixed texts in `src/texts.py`.
- Answers come only from the documents. Never add medical facts to prompts or code.
- Copy documents exactly as published. Never merge, rewrite or edit them by hand or with AI:
  change `data/topics.yaml` and run the collect script.
- MedlinePlus topic summaries are the only approved source. Its encyclopedia (A.D.A.M.) is not.
- Personal details are hidden in `reply_to` before anything reaches the AI or is saved.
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
| `src/safety.py` | Warning signs, children, pregnancy and doses, without AI |
| `src/understand.py` | AI: kind of message, and the question in English |
| `src/knowledge/index.py` | Search index |
| `src/answer.py` | AI: choose excerpts and write; code checks the result |
| `src/texts.py` | Every fixed text in Portuguese and English, interface included |
| `src/glossary.py` | Words the AI translates wrongly |
| `src/models.py` | Gemini and Ollama models |
| `src/history.py` | Saved conversations |
| `src/privacy.py` | Hides contacts and identity numbers |
| `.streamlit/config.toml` | Opens only on this computer |
| `src/knowledge/documents.py` | Format of the medical documents |
| `scripts/collect.py` | Downloads the documents |
| `scripts/ingest.py` | Builds the search index |
| `scripts/evaluate.py` | Measures the app and writes `docs/evaluation/<model>.md` |
| `data/safety/red_flags.yaml` | The warning signs |
| `data/safety/medicines.yaml` | Medicine names used to check answers |
| `data/glossary-pt.yaml` | The glossary |
| `data/topics.yaml` | Which summaries each topic uses |
| `data/knowledge_base/` | Medical documents |
| `data/evaluation/questions.yaml` | Questions used to measure quality |

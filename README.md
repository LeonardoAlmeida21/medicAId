# medicAId 🩺

[![tests](https://github.com/LeonardoAlmeida21/medicAId/actions/workflows/tests.yml/badge.svg)](https://github.com/LeonardoAlmeida21/medicAId/actions/workflows/tests.yml)

A chatbot that answers health questions using medical documents, instead of
relying on what an AI model happens to remember.

> **This is a demonstration, not medical advice.** No health professional has
> reviewed its content. In an emergency call 112.

## What works today

- Answers questions about **knee problems**, in the language you write in.
- Uses 30 [MedlinePlus](https://medlineplus.gov) summaries on 10 topics, copied word for word and
  each linked to its original page.
- Runs with **Google Gemini** (cloud) or **Ollama** (on your computer, without a key).
- Keeps the conversation history on your computer.

**Known limits**, all covered by the [plan](docs/superpowers/specs/2026-12-23-base-unica-design.md) (in Portuguese):

- The documents cover 10 topics, but the app only answers about the knee until it can
  recognise emergencies.
- Emergencies are left to the AI to notice. There is no separate check yet.
- It does not always follow the conversation ("it still hurts").
- There is no login: anyone who types a patient ID sees that history. Do not enter real data.

## Install

You need Python 3.11 or newer.

```bash
git clone https://github.com/LeonardoAlmeida21/medicAId.git
cd medicAId
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env
```

Then open `.env` and choose one option:

**A. Gemini.** Create a key in [Google AI Studio](https://aistudio.google.com/apikey) and
paste it after `GOOGLE_API_KEY=`. Your questions are sent to Google.

**B. Ollama.** Set `AI_PROVIDER=OLLAMA`, install [Ollama](https://ollama.com) and download
the two models (about 6 GB). Without a graphics card, an answer can take a few minutes.

```bash
ollama pull llama3.1
ollama pull bge-m3
```

## Run

Prepare the medical documents. Repeat this if you change them or switch between Gemini and Ollama:

```bash
python -m scripts.ingest
```

Start the app:

```bash
streamlit run app.py
```

## Change what it knows

[`data/topics.yaml`](data/topics.yaml) lists the topics. Add the exact English title of any
[MedlinePlus health topic](https://medlineplus.gov/all_healthtopics.html), then run:

```bash
python -m scripts.collect
python -m scripts.ingest
```

If a health professional checks a document, write their name in its `reviewed_by` line. It is
cleared automatically when MedlinePlus changes the text.

## How it works

```mermaid
graph TD
    User(Question) --> Router{About the knee?}
    Router -->|Yes| Specialist(Search the documents and answer)
    Router -->|No| Fallback(Explain what the app covers)
    Specialist <--> Index[(ChromaDB: medical documents)]
    Specialist --> History[(SQLite: history)]
    Fallback --> History
```

| Folder | What is inside |
|---|---|
| `app.py` | The interface |
| `src/` | Settings, AI models, search and conversation flow |
| `scripts/` | Downloading and preparing the documents |
| `data/knowledge_base/` | The medical documents, with their origin |
| `data/evaluation/` | 50 questions used to measure quality |
| `tests/` | Automatic tests |

## Tests

They need no key and no internet connection:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Roadmap

1. ✅ A working foundation: current models, clear errors, automatic tests
2. ✅ Ten common topics with traceable sources (MedlinePlus)
3. Emergency check, and saying "I don't know" when there is no information
4. Measured quality, using a fixed set of test questions
5. Clearer interface and better privacy

Source of the medical texts: MedlinePlus, National Library of Medicine. MedlinePlus does not
endorse this project.

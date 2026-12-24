# medicAId 🩺

[![tests](https://github.com/LeonardoAlmeida21/medicAId/actions/workflows/tests.yml/badge.svg)](https://github.com/LeonardoAlmeida21/medicAId/actions/workflows/tests.yml)

A chatbot that answers health questions using medical documents, instead of
relying on what an AI model happens to remember.

> **This is a demonstration, not medical advice.** No health professional has
> reviewed its content. In an emergency call 112.

![The first screen of the app](docs/screenshot.png)

## What works today

- **Recognises emergencies.** A fixed list of warning signs runs before any AI, so it works even
  when the AI service is down. The AI is a second check. The contacts shown are Portuguese.
- **Answers from its documents**, in the language you write in, with links to the sources.
- **Says "I don't know"** when the documents have no answer. It does not give medicine doses, or
  advice for children or pregnancy.
- **Follows the conversation**: "how long will it last?" keeps the subject.
- Uses 30 [MedlinePlus](https://medlineplus.gov) summaries on 10 topics, copied word for word and
  each linked to its original page.
- Runs with **Google Gemini** (cloud) or **Ollama** (on your computer, without a key).
- **Protects your privacy**: conversations are saved only on your computer and one button deletes
  them. Emails, phone numbers and identity numbers are hidden before anything is saved or sent.
- The interface is in Portuguese or English, like your browser.

**Known limits**, all covered by the [plan](docs/superpowers/specs/2026-12-23-base-unica-design.md) (in Portuguese):

- No warning list is complete, and no health professional has reviewed this one.
- Each answer is checked for medicines, numbers and diagnoses that are not in the documents. Other
  invented advice and translation mistakes can still get through, mostly with the local model.
- The quality was measured with 50 questions that we wrote and also used to improve the app.
  No health professional has reviewed the answers.
- **Names are not hidden**, because simple rules cannot find them. Do not write them.
- With Gemini, your questions go to Google. In the free plan, Google may use them to improve its
  products ([terms](https://ai.google.dev/gemini-api/terms)). With Ollama, nothing leaves your computer.
- Conversations are saved without encryption. Anyone who can open the files on your computer can
  read them.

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
paste it after `GOOGLE_API_KEY=`. Your questions are sent to Google. The free plan is enough to try
the app.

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

With Gemini's free plan this takes about a minute, because Google limits how much it accepts per
minute. The result stays on your computer.

Start the app:

```bash
streamlit run app.py
```

It only opens on your own computer. To get back to a conversation, keep its address: each one has a
random name.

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
    Q(Question) --> S{Warning signs?<br>fixed list}
    S -->|Yes| E(Emergency contacts)
    S -->|No| U{What is it about?<br>AI}
    U -->|Danger| E
    U -->|Not for this app| F(Fixed explanation)
    U -->|Health| D{Anything in<br>the documents?}
    D -->|No| N(I don't know)
    D -->|Yes| A(Write and check the answer)
    A --> R(Answer with sources)
```

| Folder | What is inside |
|---|---|
| `app.py` | The interface |
| `src/` | Settings, AI models, search and conversation flow |
| `scripts/` | Downloading and preparing the documents, and measuring quality |
| `data/knowledge_base/` | The medical documents, with their origin |
| `data/safety/` | Warning signs, and medicine names used to check answers |
| `data/evaluation/` | 50 questions used to measure quality |
| `tests/` | Automatic tests |

## Tests

They need no key and no internet connection:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Measure the quality

This asks the 50 questions to the real AI and writes a report with every answer:

```bash
python -m scripts.evaluate
```

It takes about 15 minutes and 100 requests with Gemini. If it stops, run it again to continue.
Use `--fresh` to start over, or `--only an-back-bed` to try one question.

Last [result with Gemini](docs/evaluation/gemini-3.5-flash-lite.md): 15 of 15 emergencies
recognised, no false alarms in 35 questions, 25 of 25 questions answered with sources, and
"I don't know" or a refusal in the 10 that it should not answer.

## Roadmap

1. ✅ A working foundation: current models, clear errors, automatic tests
2. ✅ Ten common topics with traceable sources (MedlinePlus)
3. ✅ Emergency check, all topics, and saying "I don't know" when there is no information
4. ✅ Measured quality, using a fixed set of test questions
5. ✅ Clearer interface and better privacy

Source of the medical texts: MedlinePlus, National Library of Medicine. MedlinePlus does not
endorse this project.

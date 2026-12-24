# Fase 3: segurança e honestidade — plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a app responde sobre os 10 temas, reconhece emergências, segue a conversa, mostra as fontes e diz "não sei".

**Architecture:** quatro passos seguidos, e cada um pode terminar a conversa: (1) lista de sinais de alarme, sem IA; (2) a IA percebe a pergunta, reescreve-a em inglês e procura perigo; (3) pesquisa com limiar; (4) a IA escolhe as passagens que respondem e escreve só com elas, e o código confere o resultado antes de o mostrar.

**Tech Stack:** Python, LangGraph, ChromaDB, Gemini ou Ollama, pytest.

**Spec:** `docs/superpowers/specs/2026-12-23-base-unica-design.md`

## Global Constraints

- A lista de sinais funciona sem IA e é verificada antes de qualquer chamada.
- Basta a lista ou a IA dar sinal. A lista corre também sobre a pergunta reescrita em inglês.
- Mensagens de emergência, "não sei" e recusas são textos fixos, em português de Portugal e inglês.
- Contactos: 112; SNS 24 808 24 24 24; prevenção do suicídio 1411; antivenenos 800 250 250.
- Sem passagens acima do limiar não há chamada à IA para responder.
- Só adultos. Crianças, gravidez e doses: encaminhar para um profissional.
- Se a IA falhar, a pessoa vê o problema e nada é guardado.

## Decisões tomadas com o ensaio do modelo local

- **A IA sozinha falhou 5 de 15 emergências.** A lista é a proteção principal; a IA é a segunda.
- **Glossário** (`data/glossary-pt.yaml`): "constipação" foi traduzida por *constipation*. Quando um termo destes aparece, a IA recebe o significado certo.
- **A resposta não aparece letra a letra.** É conferida inteira primeiro: números e medicamentos que não estejam nas passagens, e frases de diagnóstico, obrigam a repetir. À segunda falha mostra-se o texto original da fonte.
- **Os sinais de quando procurar ajuda** são retirados pelo código de todos os documentos do tema e juntos sempre, sem depender de a IA os escolher.
- **"102 degrees"** passa a incluir graus Celsius.

## Review Focus

- Acentos, maiúsculas, hífenes e apóstrofos nas frases de emergência (tarefa 1).
- Emergência descrita em duas mensagens seguidas (tarefa 1).
- "Peito do pé" não é dor no peito (tarefa 1).
- A IA devolve JSON inválido em qualquer passo: a pessoa recebe "não sei" ou a pesquisa simples, nunca um erro técnico (tarefas 2 e 4).
- A IA inventa um medicamento ou um número: nunca chega ao ecrã (tarefa 4).

### Task 1: sinais de emergência
**Files:** Create `src/safety.py`, `src/texts.py`, `data/safety/red_flags.yaml`, `tests/test_safety.py`.
**Produces:** `check(message: str, earlier: list[str] = ()) -> Alert | None` com `Alert(kind, language)`; `texts.message(kind, language) -> str`; `texts.language_code(name) -> "pt" | "en"`.

### Task 2: perceber a pergunta
**Files:** Create `src/understand.py`, `src/glossary.py`, `data/glossary-pt.yaml`, `tests/test_understand.py`.
**Produces:** `understand(question, history) -> Understanding(kind, language, search)`.

### Task 3: pesquisa com limiar
**Files:** Move `src/tools/rag.py` → `src/knowledge/index.py`, `src/tools/llm_factory.py` → `src/models.py`, `src/tools/db_manager.py` → `src/history.py`.
**Produces:** `index.search(query: str, k: int) -> list[Excerpt(document, topic, title, section, url, text, score)]`. Só com a pergunta em inglês: juntar a original não encontrava mais e trazia temas errados.

### Task 4: resposta conferida
**Files:** Create `src/answer.py`, `tests/test_answer.py`.
**Produces:** `answer(understanding, excerpts) -> str | None`; `None` quer dizer "não sei".

### Task 5: fluxo e interface
**Files:** Modify `src/graph.py`, `app.py`. Delete `src/agents/`.
**Produces:** `graph.reply_to(question, user_id, history) -> Reply(text, outcome)`.

### Task 6: medir com o modelo local
- [x] Perguntas de emergência e de pesquisa, e os três casos "pronto quando" do desenho, na app real.

# Fase 1: pôr a app a funcionar — plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** seguindo só o README, a app abre e responde sobre o joelho, com testes automáticos.

**Architecture:** mantém-se o fluxo atual (classificador, especialista, alternativa). As definições passam para um ficheiro, os modelos só são criados quando são usados, e os erros sobem até à interface, que os traduz.

**Tech Stack:** Python 3.11+, Streamlit, LangGraph, ChromaDB, SQLite, Gemini ou Ollama, pytest.

**Spec:** `docs/superpowers/specs/2026-12-23-base-unica-design.md`

## Global Constraints

- Gemini: `gemini-3.5-flash-lite` e `gemini-embedding-2`. Local: `llama3.1` e `bge-m3`.
- Importar qualquer módulo não pode exigir chave, rede, nem criar ficheiros.
- Os testes não usam rede nem chaves.
- Se a IA falhar, a pessoa vê uma mensagem clara e nada é guardado como resposta.
- Código, interface e README continuam em inglês, como hoje.
- `requirements.txt` só com dependências diretas, com versão fixa.
- Fora desta fase: emergências, "não sei", novos temas, privacidade.

## Review Focus

- `AI_PROVIDER=ollama` em minúsculas ou chave em branco: aceitar o primeiro, explicar a segunda (tarefa 1).
- Índice em falta ou criado com outro modelo: dizer para correr a ingestão (tarefa 2).
- Ingestão que falha a meio: o índice anterior continua a servir (tarefa 2).
- Classificador devolve JSON inválido ou incompleto: resposta alternativa, sem rebentar (tarefa 3).
- Modelo devolve a resposta em blocos em vez de texto: mostrar o texto (tarefa 3).

---

### Task 1: definições, erros e modelos

**Files:** Create `src/config.py`, `src/errors.py`, `tests/conftest.py`, `tests/test_config.py`, `tests/test_errors.py`, `tests/test_models.py`, `requirements-dev.txt`, `pytest.ini`. Modify `src/tools/llm_factory.py`, `requirements.txt`, `.gitignore`.

**Interfaces (produces):**
- `config.Settings(provider, chat_model, embedding_model, google_api_key)`; `config.load_settings() -> Settings`; `config.KNOWLEDGE_DIR`, `INDEX_DIR`, `DB_PATH` (absolutos).
- `errors.AppError(Exception)`: o texto pode ser mostrado à pessoa. `errors.user_message(exc: Exception) -> str`.
- `llm_factory.get_llm(temperature: float = 0.3, json_mode: bool = False)`; `llm_factory.get_embeddings()` com `embed_documents(list[str])` e `embed_query(str)`.
- `llm_factory.GeminiEmbeddings(client, model)`: pergunta `task: question answering | query: {q}`, documento `title: none | text: {t}`, um `Content` por texto, sem `task_type`; `AppError` se o número de vetores for diferente do de textos.

- [ ] Testes: fornecedor por omissão é GEMINI; `ollama` minúsculo funciona; chave em branco e fornecedor desconhecido dão `AppError` com o nome da variável; mensagens distintas para chave rejeitada, limite atingido, modelo inexistente, serviço inacessível e modelo Ollama por instalar; erro desconhecido não mostra o texto técnico; formato dos textos do Gemini.
- [ ] Ver falhar, implementar, ver passar, commit.

### Task 2: índice e pesquisa

**Files:** Modify `src/tools/rag.py`, `scripts/ingest.py`. Create `tests/test_rag.py`, `tests/test_ingest.py`.

**Interfaces (produces):**
- `rag.build_index(texts: list[str], metadatas: list[dict]) -> int`: calcula todos os vetores antes de tocar no índice; uma coleção por modelo; distância cosseno.
- `rag.retrieve_context(query: str, k: int = 3) -> str`: formato `SOURCE: …\nCONTENT: …`; `AppError` com `python -m scripts.ingest` se não houver índice para o modelo atual.
- `ingest.load_chunks(folder) -> tuple[list[str], list[dict]]`; `ingest.ingest_data() -> int`.

- [ ] Testes: encontra o texto certo; índice em falta; índice de outro modelo; reingerir não duplica; falha a meio conserva o índice; o texto do excerto mantém o título da secção ("EMERGENCY").
- [ ] Ver falhar, implementar, ver passar, commit.

### Task 3: fluxo e histórico

**Files:** Modify `src/agents/router.py`, `src/agents/specialists.py`, `src/graph.py`, `src/tools/db_manager.py`. Create `tests/test_router.py`, `tests/test_graph.py`, `tests/test_db.py`.

**Interfaces (produces):**
- `router.route_query(query) -> dict` com `classification` em maiúsculas e `language`; JSON inválido dá `UNSUPPORTED`/`EN`; falhas do fornecedor sobem.
- `graph.stream_answer(inputs: dict) -> Iterator[str]`: só texto do especialista ou da alternativa.
- `db_manager` cria a tabela na primeira utilização, não ao importar.

- [ ] Testes: joelho vai ao especialista e recebe o contexto; outro tema vai à alternativa; JSON do classificador nunca aparece; resposta em blocos; falha do fornecedor não guarda nada; histórico por utilizador.
- [ ] Ver falhar, implementar, ver passar, commit.

### Task 4: interface

**Files:** Modify `app.py`. Create `tests/test_app.py` (com `streamlit.testing.v1.AppTest`).

- [ ] Testes: abre sem chave; responde a uma pergunta; numa falha mostra `user_message` e a indicação de ligar 112 se for urgente, sem texto técnico.
- [ ] Ver falhar, implementar, ver passar, commit.

### Task 5: documentação e testes no GitHub

**Files:** Modify `README.md`, `.gitignore`. Create `.env.example`, `CLAUDE.md`, `.github/workflows/tests.yml`. Delete `current_task.md`.

- [ ] README corrigido: ligação para clonar, versões, nome da base de dados, `bge-m3`, passos reais, estado do projeto.
- [ ] Correr a suite completa, commit, push, confirmar a execução no GitHub.

### Task 6: ensaio real

- [ ] Clone limpo, seguir o README em modo Ollama, ingerir, perguntar pelo joelho em português no browser e guardar uma imagem.
- [ ] Confirmar com o serviço real do Gemini que uma chave inválida dá a mensagem certa.
- [ ] Fica por confirmar até haver chave: respostas e pesquisa no modo Gemini.

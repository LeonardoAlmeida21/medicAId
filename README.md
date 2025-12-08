# medicAId 🩺 | AI-Powered Triage System

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![LangChain](https://img.shields.io/badge/LangChain-0.1-green)
![LangGraph](https://img.shields.io/badge/LangGraph-Stateful-orange)
![Ollama](https://img.shields.io/badge/Ollama-Local_AI-black)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-red)

---

## System Architecture

The project implements a **Router-Specialist Pattern** to ensure efficiency and clinical safety.

```mermaid
graph TD
    User(User Input) --> Router{Router Agent}
    Router -->|Intent: KNEE| Specialist(Specialist Agent)
    Router -->|Intent: OTHER| Fallback(Fallback Agent)
    
    subgraph "Clinical Brain (RAG)"
        Specialist <-->|Retrieve Context| VectorDB[(ChromaDB)]
        VectorDB <-->|Ingest| Protocols(Medical .md Files)
    end
    
    Specialist --> Logger(SQL Audit Log)
    Fallback --> Logger
    Logger --> UI[Streamlit Interface]
```

### Key Components:

1.  **Router Agent:** Uses a **Hybrid Engine** (switching between `Gemini-2.5-Flash-lite` and `Llama 3.1`) to classify user intent (`KNEE`, `UNSUPPORTED`) and detect the language.
2.  **Specialist Agent:** A grounded agent that retrieves verified clinical protocols (NHS/Mayo Clinic data) from **ChromaDB** before generating advice. It strictly follows the "No Diagnosis" safety rule.
3.  **Fallback Node:** Handles unsupported topics or greetings dynamically in the user's detected language.
4.  **Audit Layer:** A **SQLite** database records every interaction (User ID, Query, Response, Timestamp) for clinical auditing and history tracking.

-----

## Key Features
  * **Hybrid AI Engine:** Switch between **Google Gemini** (Cloud) for speed or **Llama 3** (Local via Ollama).
  * **Clinical Grounding:** Responses are strictly based on ingested medical protocols (RAG), minimizing hallucinations.
  * **Context Awareness:** The system retains conversation history during the session for natural follow-up questions.
  * **Persistence:** Patient interactions are saved to disk (`ortho.db`), allowing history review across sessions.
  * **Multi-Language Support:** The system automatically detects the user's language (PT, EN, ES, FR...) and responds accordingly.
  * **Scalable Routing:** Easy to add new medical specialties (e.g., Back, Shoulder) by updating the allowlist configuration.

-----

## Roadmap & Future Horizons

### Phase 1: Immediate Priorities 
*Focus on content expansion and basic compliance.*
- [ ] **Expand Knowledge Base:** Add `back.md` and `shoulder.md` protocols.
- [ ] **PII Redaction:** Implement Regex-based filtering to mask names and phone numbers before SQL logging. (High priority for GDPR)
- [ ] **Unit Testing:** Add `pytest` for the Router and Intent Classification logic.

### Phase 2: Engineering & Infrastructure 
*Focus on robustness and deployment.*
- [X] **Local LLM Integration:** Refactor `specialists.py` to support local LLM for fully offline, privacy-first inference.
- [ ] **Dockerization:** Create a `Dockerfile` and `docker-compose.yml` to bundle the Streamlit app and ChromaDB.
- [ ] **Authentication:** Replace the current ID simulation with OAuth2 (Google/Auth0).

### Phase 3: Research & Advanced Features 
*Focus on multimodal capabilities and clinical validation.*
- [ ] **Multimodal Analysis:** Integrate a vision enabled LLM to analyze user-uploaded photos of swelling or bruising.
- [ ] **RAG Evaluation Pipeline:** Implement a framework (e.g., Ragas or TruLens) to mathematically score the faithfulness of medical answers.
- [ ] **Clinical Red Teaming:** Automated adversarial testing to ensure the model refuses to answer non-orthopedic medical questions (e.g., cardiology).

-----

## 🛠️ Installation & Setup

### 1\. Clone the Repository

```bash
git clone [https://github.com/LeonardoAlmeida21/medicAId.git](https://github.com/LeonardoAlmeida21/medicAId.git)
cd medicAId
```

### 2\. Create Virtual Environment

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate
```

### 3\. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4\. Configure Environment

Create a `.env` file in the root directory. You can choose your AI 
provider:

**Option A: Cloud (Google Gemini)**
*Recommended if you have the availability.*

```text
# AI CONFIGURATION
AI_PROVIDER=GEMINI
GOOGLE_API_KEY=your_gemini_api_key_here
```

**Option B: Local (Ollama)**
*Offline use.*

1.  Install [Ollama](https://ollama.com).
2.  Download the model by running this in your terminal:
    ```bash
    ollama run llama3.1
    ```
3.  Set your `.env` configuration:
    ```text
    # AI CONFIGURATION
    AI_PROVIDER=OLLAMA
    # No API key needed for local mode
    ```

## How to Run

### Step 1: Ingest Medical Knowledge (Build the Brain)

This script reads the `.md` files from `data/knowledge_base/` and vectorizes them into ChromaDB.

```bash
python -m scripts.ingest
```

### Step 2: Initialize Database (Build the Memory)

This sets up the SQLite database for audit logging.

```bash
python -m src.tools.db_manager
```

### Step 3: Launch the Application

Start the Streamlit web interface.

```bash
streamlit run app.py
```

-----

## 📂 Project Structure

```text
medicAId/
├── data/
│   ├── knowledge_base/     # Raw medical protocols (Markdown)
│   ├── chroma_db/          # Vector Store (Generated)
│   └── ortho.db            # SQL Audit Log (Generated)
├── scripts/
│   └── ingest.py           # ETL pipeline for RAG
├── src/
│   ├── agents/
│   │   ├── router.py       # Intent classification logic
│   │   └── specialist.py   # RAG-based medical advisor
│   ├── tools/
│   │   ├── rag.py          # Vector retrieval tool
        ├── llm_specialist.py  
│   │   └── db_manager.py   # SQL persistence tool
│   └── graph.py            # LangGraph State Machine
├── app.py                  # Streamlit Frontend
├── requirements.txt        # Project dependencies
└── README.md               # Documentation
```

-----

## ⚠️ Disclaimer

**This tool is a prototype for educational and demonstration purposes only.**
It is not a certified medical device and should not be used for actual medical diagnosis or emergency triage. Always consult a qualified healthcare professional for medical concerns.

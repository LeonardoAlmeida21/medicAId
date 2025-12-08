# Refactoring Task: Implement LLM Factory Pattern

You are an expert Python developer. Your task is to refactor the existing codebase to implement a "Factory Pattern" for LLM instantiation. This will allow the application to switch between Google Gemini (Cloud) and Llama 3.1 (Local via Ollama) based on an environment variable.

Follow the steps below sequentially.

## Step 1: Create the Factory Module

Create a new file at `src/tools/llm_factory.py`.

**Requirements for this file:**
1.  Import `os` and `load_dotenv`.
2.  Import `ChatGoogleGenerativeAI` from `langchain_google_genai`.
3.  Import `ChatOllama` from `langchain_community.chat_models`.
4.  Define a function named `get_llm` that accepts two arguments:
    * `temperature` (float, default 0.3)
    * `json_mode` (boolean, default False)
5.  **Logic within `get_llm`:**
    * Retrieve the environment variable `AI_PROVIDER`. Default to "GEMINI" if not set.
    * **Case "OLLAMA":** Return an instance of `ChatOllama` using model `"llama3.1"`. Pass the `temperature`. If `json_mode` is True, set the `format` parameter to `"json"`.
    * **Case "GEMINI":** Retrieve `GOOGLE_API_KEY`. If missing, raise a ValueError. Return an instance of `ChatGoogleGenerativeAI` using model `"gemini-1.5-flash"`. Pass the `temperature` and the `api_key`.

## Step 2: Refactor the Router Agent

Update the file `src/agents/router.py`.

**Instructions:**
1.  Remove the existing imports for `ChatGoogleGenerativeAI`, `os`, and `load_dotenv`.
2.  Import the new `get_llm` function from `src.tools.llm_factory`.
3.  Remove the direct instantiation of the `llm` variable and the API key loading logic.
4.  Re-define the `llm` variable by calling `get_llm`.
    * **Configuration:** You must strictly set `temperature=0` and `json_mode=True` (this is critical for the classification task).
5.  Keep the rest of the file (prompts, `route_query` function, and main execution block) exactly as is.

## Step 3: Refactor the Specialist Agent

Update the file `src/agents/specialist.py`.

**Instructions:**
1.  Remove the existing imports for `ChatGoogleGenerativeAI` and `load_dotenv`.
2.  Import the new `get_llm` function from `src.tools.llm_factory`.
3.  Remove the direct instantiation of the `llm` variable.
4.  Re-define the `llm` variable by calling `get_llm`.
    * **Configuration:** Set `temperature=0.3` and `json_mode=False`.
5.  Ensure the rest of the logic (system prompts, `retrieve_context`, and `generate_diagnosis`) remains unchanged.

## Step 4: Refactor the Graph (Fallback Node)

Update the file `src/graph.py`.

**Instructions:**
1.  Remove the existing imports for `ChatGoogleGenerativeAI` and `load_dotenv`.
2.  Import the new `get_llm` function from `src.tools.llm_factory`.
3.  Locate where `fallback_llm` is defined.
4.  Replace the direct instantiation with a call to `get_llm`.
    * **Configuration:** Set `temperature=0.3` and `json_mode=False`.
5.  Do not modify the state definitions, nodes, or edge logic.

## General constraints
* Do not remove existing comments unless they are related to the old API key loading.
* Ensure all new imports use absolute paths (e.g., `from src.tools...`).
* The code must remain compatible with the existing `streamlit` app.
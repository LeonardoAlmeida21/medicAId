import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama

def get_llm(temperature: float = 0.3, json_mode: bool = False):
    load_dotenv()
    ai_provider = os.getenv("AI_PROVIDER", "GEMINI")

    if ai_provider == "OLLAMA":
        config = {"temperature": temperature}
        if json_mode:
            config["format"] = "json"
        return ChatOllama(model="llama3.1", **config)
    elif ai_provider == "GEMINI":
        google_api_key = os.getenv("GOOGLE_API_KEY")
        if not google_api_key:
            raise ValueError("GOOGLE_API_KEY not found in environment variables.")
        return ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite", temperature=temperature, google_api_key=google_api_key)
    else:
        raise ValueError(f"Unsupported AI_PROVIDER: {ai_provider}")

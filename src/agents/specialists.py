import os
from re import A
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# Import the memory tool created earlier
# Note: 'src.tools.rag' assumes you run the script from the project root via 'python -m ...'
# But for direct testing, let's import with try/except for convenience
try:
    from src.tools.rag import retrieve_context
except ImportError:
    # Hack para quando corres o ficheiro diretamente dentro da pasta agents
    import sys
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
    from src.tools.rag import retrieve_context


load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite", 
                             temperature = 0.3, 
                             google_api_key = api_key)


specialist_system_prompt = """
You are Dr. medicAId, a virtual medical assistant for an health company.
Your goal is to provide triage advice based STRICTLY on the provided context.

INPUT DATA:
- User Query: {query}
- Clinical Context: {context}
- Target Language: {language}

PREVIOUS CONVERSATION HISTORY:
{history}

GUIDELINES:
1. **GROUNDING:** Use ONLY the information in the "Clinical Context". Do not invent treatments or diagnoses not listed there.
2. **SAFETY:** If the context mentions "Emergency" or "Urgent Care" signs that match the user's query, prioritize telling them to see a doctor immediately.
3. **EMPATHY:** Be professional but empathetic. Start by acknowledging their pain.
4. **LANGUAGE:** You MUST answer in the "Target Language" ({language}). Translate the medical concepts naturally.
5. **LIMITATION:** If the context is empty or irrelevant, say: "I'm sorry, I don't have specific information about that in my clinical protocols yet."
6. **CONTEXT AWARENESS:** Look at the "PREVIOUS CONVERSATION HISTORY". If the user mentions "it still hurts" or refers to a past event (like hitting a wall), use that context.

STRUCTURE OF RESPONSE:
- **Assessment:** Briefly explain what might be happening based on the text and incorporate history if available.
- **Recommendations:** Bullet points of self-care found in the context.
- **Warning:** A clear disclaimer that this is AI advice, not a doctor.
"""


def generate_diagnosis (user_query: str, language: str, chat_history: list =[]):
    # get context, search db using user's query
    context_text = retrieve_context(user_query)
    if not context_text:
        print("No relevant clinical info was found")
        context_text = "No relevant clinical protocols found for this query."

    history_text = ""
    for msg in chat_history:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        history_text += f"{role.upper()}: {content}\n"

    prompt = ChatPromptTemplate.from_messages([
        ("system", specialist_system_prompt),
        ("human", "Patient says: {query}"),
    ])

    chain = prompt | llm | StrOutputParser()

    try:
        print("medicAId is thinking ... ")
        response = chain.invoke({
            "query": user_query,
            "context": context_text,
            "language": language,
            "history" : history_text
        })
        return response
    except Exception as e:
        return f"Error generating diagnosis: {e}"
    

if __name__ == "__main__":
    # Test: User complains about knee
    user_input = "My knee hurts a bit after playing football."
    test_language = "EN"
    
    print(f"User: {user_input}")
    print("-" * 40)
    
    answer = generate_diagnosis(user_input, language= test_language)
    
    print("-" * 40)
    print("Answer:\n")
    print(answer)

    
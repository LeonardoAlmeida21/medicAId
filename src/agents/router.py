import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

load_dotenv()
os.environ["GOOGLE_API_KEY"] = os.getenv("GOOGLE_API_KEY")

llm = ChatGoogleGenerativeAI(model = "gemini-2.5-flash-lite", temperature = 0)
# temp= 0 since precision > criativity in this case 

# more categories have to be introduced in prompt
router_system_prompt = """
You are an expert Triage Router for a musculoskeletal health app called 'OrthoTriage'.
Your ONLY job is to classify the user's input into a specific category and detect the language.

VALID CATEGORIES:
1. "KNEE" -> The user mentions knee pain, meniscus, ACL, swelling in the knee, etc.
2. "UNSUPPORTED" -> The user asks about feet, hands, coding, cooking, or anything unrelated to Knee or Back.
3. "GREETING" -> The user just says "Hello", "Hi", "Bom dia", etc., without symptoms.

OUTPUT FORMAT:
You must return a valid JSON object with exactly two keys:
- "classification": One of ["KNEE", "BACK", "UNSUPPORTED", "GREETING"]
- "language": The ISO code of the detected language (e.g., "PT", "EN", "ES").

EXAMPLE 1:
Input: "Dói-me imenso o joelho quando subo escadas."
Output: {{ "classification": "KNEE", "language": "PT" }}

EXAMPLE 2:
Input: "My back hurts."
Output: {{ "classification": "BACK", "language": "EN" }}

EXAMPLE 3:
Input: "How do I bake a cake?"
Output: {{ "classification": "UNSUPPORTED", "language": "EN" }}
"""


def route_query(user_query: str):
    
    #ensure clean JSON output
    parser = JsonOutputParser()
    prompt = ChatPromptTemplate.from_messages([
        ("system", router_system_prompt),
        ("human","{query}"),
    ])

    # create chain (prompt -> llm > parser)

    chain = prompt | llm | parser 

    try: 
        result = chain.invoke({"query": user_query})
        return result
    except Exception as e: 
        print(f"router error: {e}")
        return {"classification": "unsupported", "language": "EN" }
    
#test 
if __name__ == "__main__":
    # Test 1: Knee context (Portuguese)
    print(route_query("Estalei o joelho a jogar futebol"))
    
    print("-" * 20)
    
    # Test 2: Unsupported context (English)
    print(route_query("What is the capital of France?"))
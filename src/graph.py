import operator
from typing import TypedDict, Annotated, Union
from langgraph.graph import StateGraph, END
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI
import os
from dotenv import load_dotenv
from src.agents.router import route_query
from src.agents.specialists import generate_diagnosis
from src.tools.db_manager import log_interaction


load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

supported_intends = ["KNEE"]

fallback_llm =  ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite",
                                       temperature=0.2, 
                                       google_api_key = api_key)

class AgentState(TypedDict):
    user_id : str #user id 
    user_query : str  #user input
    chat_history: list 
    classification: str # knee, unsupported, greeting 
    language: str # english for example 
    final_response: str #output shown in UI

#Define nodes

def router_node(state: AgentState):
    
    result = route_query(state['user_query'])
    print(f"Debug Result: {result}")

    #update router with its findings
    return{
        "classification": result["classification"],
        "language": result["language"]
    }

def specialist_node(state: AgentState):
    chat_history = state.get("chat_history", [])
    response = generate_diagnosis(state["user_query"], state["language"])
    user_id = state.get ("user_id", "guest")
    log_interaction(user_id, state["user_query"], state["classification"], response)
    return {"final_response": response}

def fallback_node(state: AgentState):

    lang = state.get("language", "EN")  #in case of a bug dictionary gets this values
    intent = state.get("classification", "unsupported")

    system_prompt = """
    You are the polite customer service layer of 'medicAId'.
    Your job is to generate a short, friendly message in the target language.
    
    RULES:
    1. Language: Answer strictly in {language}.
    2. Tone: Professional and helpful.
    
    SCENARIOS:
    - If Intent is 'GREETING': Say hello, identify yourself as medicAId, and ask about knee symptoms.
    - If Intent is 'UNSUPPORTED' or 'BACK': Apologize, say you currently only specialize in Knee issues, and suggest seeing a doctor for other problems.
    """

    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", "Intent: {intent}. Generate the message."),
    ])
    
    chain = prompt | fallback_llm | StrOutputParser()
    
    # Generate the message
    msg = chain.invoke({"intent": intent, "language": lang})

    user_id = state.get("user_id", "guest")
    log_interaction(user_id, state['user_query'], intent, msg)
            
    return {"final_response": msg}

workflow = StateGraph(AgentState)

workflow.add_node("router", router_node)
workflow.add_node("fallback", fallback_node)
workflow.add_node("specialist", specialist_node)

workflow.set_entry_point("router")

def decide_next_step(state:AgentState):
    intent = state["classification"]

    if intent in supported_intends:
        return "specialist"
    return "fallback"

workflow.add_conditional_edges(
    "router",
    decide_next_step,
    {"specialist": "specialist",
     "fallback": "fallback"
     }
)

workflow.add_edge("specialist", END)
workflow.add_edge("fallback", END)

app=workflow.compile()

#TEST
if __name__ == "__main__":
    # Test 1: Supported (Knee)
    print(f"\nSimulation 1: 'My knee hurts'")
    answer1 = app.invoke({"user_query": "My knee hurts"})
    print(f"Answer: {answer1.get("final_response")}")

    # Test 2: Unsupported
    print(f"\nSimulation 3: 'Hello'")
    answer2 = app.invoke({"user_query": "Hello"})
    print(f"Answer: {answer2.get("final_response")}")

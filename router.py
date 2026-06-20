from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import os

load_dotenv()
api_key = os.getenv("OPENAI_APIKEY")

llm = ChatOpenAI( 
    api_key=api_key,
    model = "gpt-4",
    temperature = 0

)

def route_query(query):
    prompt=f"""
    You are a router. Given a user question, decide if it should be answered by:
    - "sql" : for structured questions (counts, aggregations, filters by category, orders, dates)
    - "rag" : for semantic questions (find similar products, search by description or feeling)
    Return ONLY one word: either "sql" or "rag"
    {query}
    """
    response = llm.invoke(prompt)
    decision = response.content.strip().lower()
    return decision

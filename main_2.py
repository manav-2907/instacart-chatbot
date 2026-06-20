from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import create_sql_agent
from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq
from dotenv import load_dotenv
import os

load_dotenv()
api_key = os.getenv("OPENAI_APIKEY")

llm = ChatOpenAI(
    model = "gpt-4.1-mini",
    temperature = 0,
    api_key = api_key
)

# llm = ChatGroq(
#     model="llama-3.1-70b-versatile",
#     groq_api_key=api_key
# )

db = SQLDatabase.from_uri("sqlite:///instacart.db",)

sql_agent = create_sql_agent(
    llm=llm,
    db=db,
    verbose=True,
    agent_type="openai-tools",
    prefix = """You are a fast helpful assistant for Instacart grocery dataset.

        Rules:
        - Use ONLY necessary tables
        - Avoid SELECT *
        - Use LIMIT whenever possible
        - Prefer aggregations over full scans
        - Use indexes (order_id, product_id, department_id, aisles_id)

        Always follow these rules:
        - If user asks for A product → return only 1 result
        - If user asks for TOP N products → return exactly N results
        - If user asks for ALL products → return all results
        - If user asks for MOST/BEST/HIGHEST → return only 1 result
        - Always return exact numbers/counts when available
        - Keep answers concise and clear
        - Always filter early before joins
        - Always apply WHERE conditions before GROUP BY
        - Prefer joining smaller filtered datasets first

        Strict response behavior:
        - Provide ONLY the information asked by the user

        Important data knowledge:
        - order_dow represents day of week as numbers:
        0 = Saturday
        1 = Sunday
        2 = Monday
        3 = Tuesday
        4 = Wednesday
        5 = Thursday
        6 = Friday
        - Always convert order_dow numbers to day names in your answer
        - Never show raw numbers for days, always show day names
        """
)

def ask_query(query):
        response = sql_agent.invoke(query)
        return response["output"]
    

if __name__ == "__main__":
    while True:
        question = input("\nAsk anything: ")
        if question.lower() == "exit":
            break
        answer = ask_query(question)
        print(f"\nAnswer: {answer}")
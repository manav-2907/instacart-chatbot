from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import create_sql_agent
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import os
import json

load_dotenv()
api_key = os.getenv("OPENAI_APIKEY")

llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
    api_key=api_key
)

db = SQLDatabase.from_uri("sqlite:///instacart.db")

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

# Cache file to persist across sessions
cache_file = "query_cache.json"

# Load existing cache from disk
def load_cache():
    if os.path.exists(cache_file):
        with open(cache_file, "r") as f:
            return json.load(f)
    return {}

# Save cache to disk
def save_cache(cache):
    with open(cache_file, "w") as f:
        json.dump(cache, f, indent=2)

def ask_query(query, cache):
    # Check cache first
    query_lower = query.lower().strip()
    if query_lower in cache:
        # print("\nInstant answer from cache!")
        return cache[query_lower], False  # False = don't ask feedback

    # Not in cache — use SQL Agent
    response = sql_agent.invoke(query)
    answer = response["output"]
    return answer, True  # True = ask feedback

if __name__ == "__main__":
    cache = load_cache()
    # print(f"Cache loaded with {len(cache)} saved answers")

    while True:
        question = input("\nAsk anything: ")
        if question.lower() == "exit":
            break

        answer, ask_feedback = ask_query(question, cache)
        print(f"\nAnswer: {answer}")

        # Ask feedback only for new questions
        if ask_feedback:
            feedback = input("\nWas this answer correct? (yes/no): ").strip().lower()
            if feedback in ("yes" ,"y"):
                cache[question.lower().strip()] = answer
                save_cache(cache)
                # print("Answer saved to cache!")
                print("Thank you")
            else:
                print("Answer discarded.")

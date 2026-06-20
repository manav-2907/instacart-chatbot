from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import create_sql_agent
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import os


load_dotenv()
api_key = os.getenv("OPENAI_APIKEY")

db = SQLDatabase.from_uri("sqlite:///instacart.db")
# print(db.get_usable_table_names())
    
llm = ChatOpenAI(model="gpt-4", 
                temperature=0, 
                openai_api_key=api_key)

agent = create_sql_agent(
    llm=llm,
    db=db,
    verbose=True,   
    agent_type="openai-tools"
)

response = agent.invoke("Total number of products user 17516 buy.")
print(response["output"])
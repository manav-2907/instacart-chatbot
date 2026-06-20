import pandas as pd
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from dotenv import load_dotenv
import os

load_dotenv()
api_key = os.getenv("OPENAI_APIKEY")

products_df = pd.read_csv(r"Instacart Market Basket Analysis/products.csv")

embeddings = OpenAIEmbeddings(
    model = "text-embedding-3-small",
    api_key = api_key
)

texts = products_df["product_name"].tolist()
metadatas = [{"product_id": str(row["product_id"]),
               "product_name": row["product_name"],
               "aisle_id": str(row["aisle_id"]),
               "department_id": str(row["department_id"])}
              for _, row in products_df.iterrows()]

vector_db = FAISS.from_texts(
    texts=texts,
    embedding=embeddings,
    metadatas=metadatas
)

vector_db.save_local("faiss_db")
import pandas as pd
import sqlite3

conn = sqlite3.connect("instacart.db")

pd.read_csv(r"Instacart Market Basket Analysis\aisles.csv").to_sql("aisles",conn, if_exists="replace", index=False)
pd.read_csv(r"Instacart Market Basket Analysis\departments.csv").to_sql("departments",conn, if_exists="replace", index=False)
pd.read_csv(r"Instacart Market Basket Analysis\orders.csv").to_sql("orders",conn, if_exists="replace", index=False)
pd.read_csv(r"Instacart Market Basket Analysis\products.csv").to_sql("products",conn, if_exists="replace", index=False)
pd.read_csv(r"Instacart Market Basket Analysis\order_products__prior.csv").to_sql("order_products_prior",conn, if_exists="replace", index=False)
pd.read_csv(r"Instacart Market Basket Analysis\order_products__train.csv").to_sql("order_products_train", conn, if_exists="replace", index=False)
conn.close()
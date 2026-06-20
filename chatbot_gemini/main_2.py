from groq import Groq
from dotenv import load_dotenv
import matplotlib.pyplot as plt
import os
import json
import sqlite3
import pandas as pd
import time

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

db_path = r"C:\Users\Anonymous\Downloads\instacart.db"

def get_schema(db_path: str) -> str:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]

    lines = []
    for table in tables:
        cursor.execute(f"PRAGMA table_info({table});")
        columns = [row[1] for row in cursor.fetchall()]
        lines.append(f"Table '{table}': {', '.join(columns)}")

    conn.close()
    return "\n".join(lines)

schema = get_schema(db_path)

prompt = f"""You are an expert SQLite query generator for the Instacart grocery dataset.

DATABASE SCHEMA:
{schema}

Rules:
- Return ONLY the raw SQL query. No explanation, no markdown, no backticks.
- Always use exact column and table names from the schema above.
- ALWAYS alias every table (e.g. FROM products p, FROM order_products_prior op).
- ALWAYS prefix every column with its table alias (e.g. op.product_id, p.product_name).
- Use LIMIT whenever possible.
- Prefer aggregations over full scans.
- Always filter (WHERE) before GROUP BY.
- Never generate multiple statements. Use UNION ALL inside one query if needed.
- When using UNION ALL subqueries, SELECT only unambiguous aliased columns inside each branch,
  e.g.: SELECT op.product_id FROM order_products_prior op JOIN products p ON op.product_id = p.product_id
- When asked for "products", ALWAYS return p.product_name (not product_id) in the SELECT.
- When filtering by department name, ALWAYS join the departments table: JOIN departments d ON p.department_id = d.department_id, then filter with WHERE LOWER(d.department) = LOWER('frozen')
- When joining to get product names, always JOIN products p and SELECT p.product_name.

Important data knowledge:
- order_dow: 0=Saturday, 1=Sunday, 2=Monday, 3=Tuesday, 4=Wednesday, 5=Thursday, 6=Friday
- order_dow is stored in the 'orders' table ONLY. It does NOT exist in order_products_prior or order_products_train.
- To filter by day of week, you MUST join the 'orders' table:
  JOIN orders o ON op.order_id = o.order_id
  WHERE o.order_dow = <number>
- When user mentions a day name, convert it to the correct number using the mapping above.
  e.g. "saturday" → o.order_dow = 0, "sunday" → o.order_dow = 1
- products table does NOT have a department name column — only department_id (integer FK).
- To filter by department name, you MUST join: JOIN departments d ON p.department_id = d.department_id
- Example: SELECT p.product_name FROM order_products_prior op JOIN products p ON op.product_id = p.product_id JOIN departments d ON p.department_id = d.department_id WHERE LOWER(d.department) = LOWER('alcohol')
"""

def generate_sql(user_question: str) -> str:
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=0,
        max_tokens=2048,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": user_question}
        ]
    )
    sql = response.choices[0].message.content.strip()
    sql = sql.replace("```sql", "").replace("```", "").strip()
    return sql

def run_sql(sql: str):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        cursor.execute(sql)
    except sqlite3.OperationalError as e:
        conn.close()
        return ["Error"], [(f"SQL Error: {str(e)}",)]

    rows = cursor.fetchall()
    headers = [desc[0] for desc in cursor.description] if cursor.description else []

    conn.close()
    return headers, rows

def print_table(headers, rows):
    df = pd.DataFrame(rows, columns=headers)
    print(df)

def save_csv(headers: list, rows: list, question: str) -> None:
    if not rows:
        print("No data to save.")
        return

    df = pd.DataFrame(rows, columns=headers)

    safe_name = "".join(c if c.isalnum() or c in " _-" else "" for c in question)
    safe_name = "_".join(safe_name.strip().split())[:60]

    if not safe_name:
        safe_name = "query_result"

    filename = f"{safe_name}.csv"

    counter = 1
    base_filename = filename
    while os.path.exists(filename):
        filename = base_filename.replace(".csv", f"_{counter}.csv")
        counter += 1

    df.to_csv(filename, index=False)
    print(f"Saved to '{filename}'")

def generate_answer(user_question: str, headers: list, rows: list) -> str:
    """Turn raw SQL results into a friendly natural language answer."""
    results_text = ", ".join(headers) + "\n"
    for row in rows[:20]:
        results_text += ", ".join(str(c) for c in row) + "\n"

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=0,
        max_tokens=1024,
        messages=[
            {"role": "system", "content": (
                "You are a helpful assistant. Given a user question and SQL query results, "
                "write a concise natural language answer. "
                "For order_dow values: 0=Saturday, 1=Sunday, 2=Monday, 3=Tuesday, "
                "4=Wednesday, 5=Thursday, 6=Friday — always use day names, never numbers."
            )},
            {"role": "user", "content": f"Question: {user_question}\n\nResults:\n{results_text}"}
        ]
    )
    return response.choices[0].message.content.strip()

cache_file = "query_cache_groq.json"

def load_cache() -> dict:
    if os.path.exists(cache_file):
        try:
            content = open(cache_file).read().strip()
            if content:
                return json.loads(content)
        except (json.JSONDecodeError, ValueError):
            pass
    return {}

def save_cache(cache: dict) -> None:
    with open(cache_file, "w") as f:
        json.dump(cache, f, indent=2)

def visualize_data(headers, rows):
    if len(headers) < 2:
        print("  Need at least 2 columns for visualization.")
        return

    print("\nAvailable chart types:")
    print("1. Bar Chart")
    print("2. Line Chart")
    print("3. Pie Chart")
    print("4. Scatter Plot")

    choice = input("Select chart type (1-4): ").strip()

    rows = rows[:20]
    x = [str(r[0]) for r in rows]

    try:
        y = [float(r[1]) for r in rows]
    except:
        print("  Second column must be numeric for visualization.")
        return

    plt.figure()

    if choice == "1":
        plt.bar(x, y)
        plt.title("Bar Chart")
    elif choice == "2":
        plt.plot(x, y, marker='o')
        plt.title("Line Chart")
    elif choice == "3":
        plt.pie(y, labels=x, autopct='%1.1f%%')
        plt.title("Pie Chart")
    elif choice == "4":
        plt.scatter(x, y)
        plt.title("Scatter Plot")
    else:
        print("  Invalid choice.")
        return

    plt.xlabel(headers[0])
    plt.ylabel(headers[1])
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    cache = load_cache()
    print("Instacart assistant ready (Groq). Type 'exit' to quit.\n")

    while True:
        question = input("Ask anything: ").strip()
        if question.lower() == "exit":
            break

        key = question.lower()

        if key in cache:
            entry = cache[key]
            if isinstance(entry, str):
                entry = {"answer": entry, "sql": None}

            print(f"\nAnswer: {entry['answer']}\n")

            if entry.get("sql"):
                try:
                    start = time.time()
                    headers, rows = run_sql(entry["sql"])
                    elapsed = time.time() - start
                    print_table(headers, rows)
                    print(f"\n  \033[2mResults fetched in {elapsed:.2f}s\033[0m")

                    sv = input("\nSave as CSV? (yes/no): ").strip().lower()
                    if sv in ("yes", "y"):
                        save_csv(headers, rows, question)

                    viz = input("Do you want visualization? (yes/no): ").strip().lower()
                    if viz in ("yes", "y"):
                        visualize_data(headers, rows)

                except Exception as e:
                    print(f"  [Table error: {e}]")

            print()
            continue

        try:
            sql = generate_sql(question)
        except Exception as e:
            print(f"  [SQL generation error: {e}]\n")
            continue

        try:
            start = time.time()
            headers, rows = run_sql(sql)
            elapsed = time.time() - start
        except Exception as e:
            print(f"  [SQL execution error: {e}]")
            print(f"  [SQL was: {sql}]\n")
            continue

        if not rows:
            print("\nNo results found. The query returned no data.\n")
            continue

        answer = generate_answer(question, headers, rows)
        print(f"\nAnswer: {answer}\n")

        print_table(headers, rows)
        print(f"\n  \033[2mResults fetched in {elapsed:.2f}s\033[0m")

        sv = input("\nSave as CSV? (yes/no): ").strip().lower()
        if sv in ("yes", "y"):
            save_csv(headers, rows, question)

        viz = input("Do you want visualization? (yes/no): ").strip().lower()
        if viz in ("yes", "y"):
            visualize_data(headers, rows)

        fb = input("Was this answer correct? (yes/no): ").strip().lower()
        if fb in ("yes", "y"):
            cache[key] = {"answer": answer, "sql": sql}
            save_cache(cache)
            print("Saved. Thank you!\n")
        else:
            print("Answer discarded.\n")
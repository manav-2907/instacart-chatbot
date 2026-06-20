# 🛒 Instacart AI Assistant

A conversational AI assistant for the **Instacart Market Basket** dataset. Ask questions in plain English and get back natural-language answers, the generated SQL, result tables, charts, and downloadable CSVs.

It combines two approaches:

- **Text-to-SQL** — an LLM converts your question into a SQLite query, runs it against the Instacart database, and explains the result in natural language.
- **RAG (semantic search)** — product names are embedded into a FAISS vector store so you can search by meaning ("find products similar to organic snacks"), not just exact filters.

A lightweight **router** decides whether a question should be answered with SQL (counts, aggregations, filters by category/date) or with RAG (semantic / similarity questions).

---

## ✨ Features

- 🧠 **Natural-language → SQL** generation with a schema-aware prompt
- 💬 **Plain-English answers** generated from query results
- 🔀 **Query router** that picks SQL vs. semantic search automatically
- 🔎 **Semantic product search** using OpenAI embeddings + FAISS
- 📊 **Visualizations** — bar, line, pie, and scatter charts (matplotlib)
- 📁 **CSV export** of any result set
- ⚡ **Answer caching** so verified questions skip the LLM and run instantly
- 🖥️ **Streamlit web UI** plus a terminal (CLI) mode
- 🤖 **Multiple LLM backends** — OpenAI, Gemini, and Groq variants included

---

## 🧱 Tech Stack

| Area | Tools |
|------|-------|
| Language | Python |
| LLMs | OpenAI (GPT-4 / GPT-4o-mini), Google Gemini, Groq |
| Framework | LangChain |
| Vector store | FAISS + OpenAI embeddings (`text-embedding-3-small`) |
| Database | SQLite |
| UI | Streamlit |
| Data / charts | pandas, matplotlib |

---

## 📂 Project Structure

```
.
├── app.py              # Streamlit web UI (OpenAI)
├── main.py             # Core: SQL generation, execution, answers, caching, CLI
├── router.py           # Routes a question to "sql" or "rag"
├── setup_db.py         # Loads Instacart CSVs into instacart.db (SQLite)
├── creating_index.py   # Creates SQL indexes for faster queries
├── setup_rag.py        # Builds the FAISS vector store from product names
├── chatbot_gemini/     # Gemini-based variant
└── requirements.txt    # Python dependencies
```

> **Note:** The SQLite database (`instacart.db`) and the FAISS index (`faiss_db/`, ~290 MB) are **not** included in this repo. Generate them locally using the setup scripts below.

---

## 🚀 Getting Started

### 1. Clone and install

```bash
git clone https://github.com/manav-2907/instacart-chatbot.git
cd instacart-chatbot
pip install -r requirements.txt
```

### 2. Get the dataset

Download the **Instacart Market Basket Analysis** dataset (available on Kaggle) and place the CSV files where the setup scripts expect them (an `Instacart Market Basket Analysis/` folder by default).

### 3. Configure API keys

Create a `.env` file in the project root:

```env
OPENAI_APIKEY=your_openai_key
GEMINI_API_KEY=your_gemini_key
GROQ_APIKEY=your_groq_key
```

> ⚠️ `.env` is git-ignored — never commit your API keys.

### 4. Build the database and index

```bash
python setup_db.py        # Load CSVs into instacart.db
python creating_index.py  # Add indexes for fast queries
python setup_rag.py       # Build the FAISS vector store (uses OpenAI embeddings)
```

### 5. Run the app

**Web UI:**
```bash
streamlit run app.py
```

**Terminal mode:**
```bash
python main.py
```

---

## 💡 Example Questions

- "What are the top 10 most ordered products in the alcohol department?"
- "Which product is ordered most in the bakery department on Sunday?"
- "How many orders were placed on Saturday?"

---

## 📝 Notes

- The dataset and generated artifacts (DB + vector index) are large and excluded from version control — rebuild them with the setup scripts.
- Caching: once you confirm an answer is correct, both the answer and its SQL are cached so the same question returns instantly without an LLM call.

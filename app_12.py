import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import io
from main_11 import generate_sql, run_sql, generate_answer, load_cache, save_cache

st.set_page_config(page_title="Instacart Assistant", layout="centered")
st.title("Instacart SQL Assistant")

# Initialize session state
if "df" not in st.session_state:
    st.session_state["df"] = None
if "headers" not in st.session_state:
    st.session_state["headers"] = None
if "answer" not in st.session_state:
    st.session_state["answer"] = None
if "sql" not in st.session_state:
    st.session_state["sql"] = None
if "current_question" not in st.session_state:
    st.session_state["current_question"] = None
if "show_verify" not in st.session_state:
    st.session_state["show_verify"] = False
if "saved_to_cache" not in st.session_state:
    st.session_state["saved_to_cache"] = False

question = st.text_input(
    "Ask anything about the Instacart dataset:",
    placeholder="e.g. Top 10 most ordered products"
)

run = st.button("Run")

if run and question.strip():
    cache = load_cache()
    key = question.strip().lower()
    st.session_state["current_question"] = key
    st.session_state["saved_to_cache"] = False
    st.session_state["show_verify"] = False

    with st.spinner("Thinking..."):
        if key in cache:
            entry = cache[key]
            if isinstance(entry, str):
                entry = {"answer": entry, "sql": None}

            st.session_state["answer"] = entry["answer"]
            st.session_state["sql"] = entry.get("sql")
            st.session_state["show_verify"] = False  # already cached, no verify needed

            if entry.get("sql"):
                headers, rows = run_sql(entry["sql"])
                df = pd.DataFrame(rows, columns=headers)
                st.session_state["df"] = df
                st.session_state["headers"] = headers
        else:
            sql = generate_sql(question)
            st.session_state["sql"] = sql
            headers, rows = run_sql(sql)

            if not rows:
                st.warning("No results found.")
                st.session_state["df"] = None
                st.session_state["headers"] = None
                st.session_state["answer"] = None
                st.session_state["show_verify"] = False
            else:
                answer = generate_answer(question, headers, rows)
                st.session_state["answer"] = answer
                df = pd.DataFrame(rows, columns=headers)
                st.session_state["df"] = df
                st.session_state["headers"] = headers
                st.session_state["show_verify"] = True  # new query — show verify

# ── Display results ───────────────────────────────────────────────────────────

if st.session_state["answer"]:
    st.success(st.session_state["answer"])

if st.session_state["sql"]:
    st.code(st.session_state["sql"], language="sql")

if st.session_state["df"] is not None:
    st.dataframe(st.session_state["df"], use_container_width=True)

    # ── Verify button — always right below the dataframe ─────────────────────
    if st.session_state["show_verify"]:
        if st.button("✅ Verify & Save to Cache", type="primary", key="verify_btn"):
            cache = load_cache()
            cache[st.session_state["current_question"]] = {
                "answer": st.session_state["answer"],
                "sql": st.session_state["sql"]
            }
            save_cache(cache)
            st.session_state["show_verify"] = False
            st.session_state["saved_to_cache"] = True
            st.rerun()

if st.session_state["saved_to_cache"]:
    st.success("✅ Answer verified and saved to cache!")

# ── CSV download + charts ─────────────────────────────────────────────────────

if st.session_state["df"] is not None:
    df = st.session_state["df"]
    headers = st.session_state["headers"]

    csv_buf = io.StringIO()
    df.to_csv(csv_buf, index=False)
    st.download_button(
        label="⬇ Download CSV",
        data=csv_buf.getvalue(),
        file_name="query_result.csv",
        mime="text/csv"
    )

    if len(headers) >= 2 and len(df) >= 2:
        st.subheader("Visualize")
        chart_type = st.selectbox("Chart type", ["Bar", "Line", "Pie", "Scatter"])

        rows_data = df.values.tolist()[:20]
        x = [str(r[0]) for r in rows_data]
        try:
            y = [float(r[1]) for r in rows_data]
        except (ValueError, TypeError):
            st.info("Second column must be numeric for charts.")
            y = None

        if y is not None:
            fig, ax = plt.subplots()

            if chart_type == "Bar":
                ax.bar(x, y)
                ax.set_title("Bar Chart")
            elif chart_type == "Line":
                ax.plot(x, y, marker="o")
                ax.set_title("Line Chart")
            elif chart_type == "Pie":
                ax.pie(y, labels=x, autopct="%1.1f%%")
                ax.set_title("Pie Chart")
            elif chart_type == "Scatter":
                ax.scatter(x, y)
                ax.set_title("Scatter Plot")

            if chart_type != "Pie":
                ax.set_xlabel(headers[0])
                ax.set_ylabel(headers[1])
                plt.xticks(rotation=45)

            plt.tight_layout()
            st.pyplot(fig)
    elif len(headers) < 2:
        st.info("Need at least 2 columns to visualize.")
    elif len(df) < 2:
        st.info("Need at least 2 rows to create a meaningful visualization.")
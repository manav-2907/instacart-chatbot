import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import io
import time  
from main_1 import generate_sql, run_sql, generate_answer, load_cache, save_cache

st.set_page_config(page_title="Instacart Assistant Gemini", layout="centered")

st.markdown("""
<style>
.main .block-container {
    padding-bottom: 100px;
}
[data-testid="stBottom"] {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    background-color: white;
    padding: 12px 24px;
    border-top: 1px solid #e0e0e0;
    z-index: 999;
}
</style>
""", unsafe_allow_html=True)

st.title("Instacart SQL Assistant Gemini")

# Session state init
for k, default in [
    ("df", None), ("headers", None), ("answer", None),
    ("sql", None), ("current_question", None),
    ("show_verify", False), ("saved_to_cache", False),
    ("history", []), ("elapsed", None),  # ← ADDED elapsed
]:
    if k not in st.session_state:
        st.session_state[k] = default

# Sidebar: Question History
with st.sidebar:
    st.header("History")

    if not st.session_state["history"]:
        st.info("No questions asked yet.")
    else:
        for i, q in enumerate(reversed(st.session_state["history"])):
            st.write(f"**{len(st.session_state['history']) - i}.** {q}")

    st.divider()
    if st.button("Clear History", type="secondary"):
        st.session_state["history"] = []
        st.rerun()

# Display results
if st.session_state["answer"]:
    st.success(st.session_state["answer"])

if st.session_state["sql"]:
    st.code(st.session_state["sql"], language="sql")

if st.session_state["df"] is not None:
    st.dataframe(st.session_state["df"], use_container_width=True)
    if st.session_state["elapsed"] is not None:  # ← ADDED
        st.caption(f"⏱ Results fetched in {st.session_state['elapsed']:.2f}s")

    if st.session_state["show_verify"]:
        st.warning("This result has not been verified yet.")
        if st.button("Verify & Save to Cache", type="primary", key="verify_btn"):
            cache = load_cache()
            cache[st.session_state["current_question"]] = {
                "answer": st.session_state["answer"],
                "sql": st.session_state["sql"]
            }
            save_cache(cache)
            st.session_state["show_verify"] = False
            st.session_state["saved_to_cache"] = True
            st.rerun()
    else:
        if st.session_state["current_question"]:
            st.caption("From cache")

if st.session_state["saved_to_cache"]:
    st.success("Answer verified and saved to cache!")

# CSV + charts
if st.session_state["df"] is not None:
    df = st.session_state["df"]
    headers = st.session_state["headers"]

    csv_buf = io.StringIO()
    df.to_csv(csv_buf, index=False)
    st.download_button(
        label="Download CSV",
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

# Fixed bottom chat input
with st.container():
    col1, col2 = st.columns([5, 1])
    with col1:
        question = st.text_input(
            label="question",
            label_visibility="collapsed",
            placeholder="Ask anything about the Instacart dataset...",
            key="chat_input"
        )
    with col2:
        run = st.button("Run", use_container_width=True)

# Handle run
if run and question.strip():
    cache = load_cache()
    key = question.strip().lower()
    st.session_state["current_question"] = key
    st.session_state["saved_to_cache"] = False
    st.session_state["show_verify"] = False

    if not st.session_state["history"] or st.session_state["history"][-1] != question.strip():
        st.session_state["history"].append(question.strip())

    with st.spinner("Thinking..."):
        if key in cache:
            entry = cache[key]
            if isinstance(entry, str):
                entry = {"answer": entry, "sql": None}

            st.session_state["answer"] = entry["answer"]
            st.session_state["sql"] = entry.get("sql")
            st.session_state["show_verify"] = False

            if entry.get("sql"):
                start = time.time()
                headers, rows = run_sql(entry["sql"])
                st.session_state["elapsed"] = time.time() - start
                if headers == ["Error"]:
                    st.error(rows[0][0])
                else:
                    df = pd.DataFrame(rows, columns=headers)
                    st.session_state["df"] = df
                    st.session_state["headers"] = headers
        else:
            sql = generate_sql(question)
            st.session_state["sql"] = sql
            start = time.time()  # ← ADDED
            headers, rows = run_sql(sql)
            st.session_state["elapsed"] = time.time() - start

            if headers == ["Error"]:
                st.error(rows[0][0])
                st.session_state["df"] = None
                st.session_state["headers"] = None
                st.session_state["answer"] = None
                st.session_state["show_verify"] = False
            elif not rows:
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
                st.session_state["show_verify"] = True

    st.rerun()
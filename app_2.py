import streamlit as st
import pandas as pd
import io
from main_9 import generate_sql, run_sql, generate_answer, load_cache, save_cache

st.set_page_config(page_title="Instacart AI Assistant", page_icon="🛒")

st.title("🛒 Instacart AI Assistant")

# Load cache into session state once
if "cache" not in st.session_state:
    st.session_state.cache = load_cache()
if "result" not in st.session_state:
    st.session_state.result = None
if "feedback_given" not in st.session_state:
    st.session_state.feedback_given = False

question = st.text_input("Ask a question about Instacart data:")

if st.button("Run Query") and question.strip():
    key = question.strip().lower()
    st.session_state.feedback_given = False

    with st.spinner("Running..."):
        from_cache = False

        if key in st.session_state.cache:
            entry = st.session_state.cache[key]
            if isinstance(entry, str):
                entry = {"answer": entry, "sql": None}
            from_cache = True
            answer = entry["answer"]
            sql = entry.get("sql")
            headers, rows = (run_sql(sql) if sql else ([], []))
        else:
            sql = generate_sql(question)
            headers, rows = run_sql(sql)
            answer = generate_answer(question, headers, rows) if rows else None

    st.session_state.result = {
        "key": key, "question": question,
        "answer": answer, "sql": sql,
        "headers": headers, "rows": rows,
        "from_cache": from_cache
    }

r = st.session_state.result

if r:
    if r["from_cache"]:
        st.caption("⚡ Answered from cache")

    if r["answer"]:
        st.write(r["answer"])

    if r["rows"]:
        df = pd.DataFrame(r["rows"], columns=r["headers"])
        st.dataframe(df, use_container_width=True, hide_index=True)

        # CSV download
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        safe = "_".join(r["question"][:50].split())
        st.download_button("⬇ Download CSV", buf.getvalue(), file_name=f"{safe}.csv", mime="text/csv")

    elif not r["answer"]:
        st.warning("No results found.")

    # Feedback — only for fresh queries
    if not r["from_cache"] and r["rows"] and not st.session_state.feedback_given:
        st.write("Was this answer correct?")
        col1, col2 = st.columns([1, 1])
        with col1:
            if st.button("✓ Yes"):
                st.session_state.cache[r["key"]] = {"answer": r["answer"], "sql": r["sql"]}
                save_cache(st.session_state.cache)
                st.session_state.feedback_given = True
                st.success("Saved!")
                st.rerun()
        with col2:
            if st.button("✗ No"):
                st.session_state.feedback_given = True
                st.warning("Discarded.")
                st.rerun()
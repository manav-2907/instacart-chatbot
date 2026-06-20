import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import io
from main_11 import generate_sql, run_sql, generate_answer, load_cache, save_cache

st.set_page_config(page_title="Instacart Assistant", layout="centered")
st.title("Instacart SQL Assistant")

cache = load_cache()

question = st.text_input("Ask anything about the Instacart dataset:", placeholder="e.g. Top 10 most ordered products")

run = st.button("Run")

if run and question.strip():
    key = question.strip().lower()

    with st.spinner("Thinking..."):
        # Cache hit
        if key in cache:
            entry = cache[key]
            if isinstance(entry, str):
                entry = {"answer": entry, "sql": None}
            st.success(entry["answer"])
            if entry.get("sql"):
                headers, rows = run_sql(entry["sql"])
                df = pd.DataFrame(rows, columns=headers)
                st.dataframe(df, use_container_width=True)
                st.session_state["df"] = df
                st.session_state["headers"] = headers
        else:
            # Generate SQL
            sql = generate_sql(question)
            headers, rows = run_sql(sql)

            if not rows:
                st.warning("No results found.")
            else:
                answer = generate_answer(question, headers, rows)
                st.success(answer)

                df = pd.DataFrame(rows, columns=headers)
                st.dataframe(df, use_container_width=True)

                st.session_state["df"] = df
                st.session_state["headers"] = headers

                # Feedback + cache
                fb = st.radio("Was this answer correct?", ["Yes", "No"], horizontal=True, key="fb")
                if fb == "Yes":
                    cache[key] = {"answer": answer, "sql": sql}
                    save_cache(cache)


# CSV download + charts (persisted across reruns via session_state)
if "df" in st.session_state:
    df = st.session_state["df"]
    headers = st.session_state["headers"]

    # CSV download
    csv_buf = io.StringIO()
    df.to_csv(csv_buf, index=False)
    st.download_button(
        label="⬇Download CSV",
        data=csv_buf.getvalue(),
        file_name="query_result.csv",
        mime="text/csv"
    )

    # Chart section
    st.subheader("Visualize")

    if len(headers) >= 2:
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
    else:
        st.info("Need at least 2 columns to visualize.")
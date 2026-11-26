"""Super Explained: a local Streamlit page. Run with: uv run streamlit run app.py"""

import os

import streamlit as st

from superx.assistant import LEVELS, ask, client

NOTICE = (
    "This is general information only, not financial advice. It does not take your "
    "personal situation into account. For advice about your own super, talk to your "
    "super fund or a licensed financial adviser."
)

st.set_page_config(page_title="Super Explained", page_icon="💬")
st.title("Super Explained")
st.write("Plain-English answers about Australian super, based on ATO and Moneysmart pages.")

client()  # loads .env
if not os.environ.get("ANTHROPIC_API_KEY"):
    st.error("ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key.")
    st.stop()

with st.form("ask"):
    question = st.text_area("Your question about super", placeholder="When can I get my super?")
    level = st.radio(
        "Reading level",
        LEVELS,
        index=1,
        horizontal=True,
        help="Simple: short and jargon-free. Standard: everyday detail. Detailed: precise, with thresholds and exceptions.",
    )
    submitted = st.form_submit_button("Explain")

if submitted and question.strip():
    with st.spinner("Checking the sources..."):
        result = ask(question.strip(), level)

    if "error" in result:
        st.error(result["error"])
    else:
        if result["response_type"] == "redirect":
            st.info(result["answer_markdown"])
        else:
            st.markdown(result["answer_markdown"])

        if result["general_info_notice"]:
            st.caption(NOTICE)

        if result["sources"]:
            st.markdown("**Sources**")
            for source in result["sources"]:
                st.markdown(
                    f"- [{source['title']}]({source['url']}) ({source['publisher']}, updated {source['page_updated']})"
                )

    with st.expander("Details"):
        u = result["usage"]
        st.write(
            f"Model {result['model']}, {u['input_tokens']} fresh input, "
            f"{u['cache_read_input_tokens']} cached input, {u['output_tokens']} output tokens. "
            f"Estimated cost USD ${result['cost_usd']:.4f}."
        )

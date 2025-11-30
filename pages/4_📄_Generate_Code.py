import asyncio
import traceback

import streamlit as st
from streamlit_ace import st_ace, KEYBINDINGS, LANGUAGES, THEMES

import helpers.sidebar
import helpers.util
import services.llm

st.set_page_config(
    page_title="Generate Code",
    page_icon="📄",
    layout="wide"
)

# Show sidebar
helpers.sidebar.show()

st.markdown("""
# Code Generation and Assistance

Use this interface to:
- Review your code
- Debug your code
- Modify your code conversationally
- Reset your workspace
""")

# Session state initialization
if "messages" not in st.session_state:
    st.session_state["messages"] = []

# Editor setup
code = st_ace(
    placeholder="Paste or write your code here...",
    language="python",
    theme="monokai",
    keybinding="vscode",
    font_size=14,
    tab_size=4,
    show_gutter=True,
    show_print_margin=True,
    wrap=True,
    auto_update=True,
    key="ace_editor"
)

col1, col2, col3, col4 = st.columns(4)

# Code Review Feature
if col1.button("Review Code"):
    with st.spinner("Reviewing code..."):
        review_prompt = f"Please provide a detailed review of the following Python code:\n\n{code}" 
        response = asyncio.run(services.llm.ask(review_prompt))
        st.markdown("### Code Review")
        st.write(response)

# Debugging Feature
error_message = st.text_input("Optional: Provide an error message for debugging context")
if col2.button("Debug Code"):
    with st.spinner("Debugging code..."):
        debug_prompt = f"Debug the following Python code:\n\n{code}\n\nError message: {error_message}" if error_message else f"Debug the following Python code:\n\n{code}"
        response = asyncio.run(services.llm.ask(debug_prompt))
        st.markdown("### Debugging Results")
        st.write(response)

# Conversational Modification Feature
modification_request = st.text_area("Provide instructions for modifying the code")
if col3.button("Modify Code"):
    with st.spinner("Modifying code..."):
        modification_prompt = f"Given the Python code below, please modify it as requested:\n\nCode:\n{code}\n\nRequest: {modification_request}" 
        response = asyncio.run(services.llm.ask(modification_prompt))
        st.markdown("### Modified Code")
        st.code(response)
        st.session_state["messages"].append({"original_code": code, "modification_request": modification_request, "modified_code": response})

# Reset Feature
if col4.button("Reset Workspace"):
    st.session_state["messages"] = []
    st.experimental_rerun()

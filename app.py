
import streamlit as st
import json
import os
import io

from ai_workflow import StudyPackWorkflow

# PAGE CONFIGURATION

st.set_page_config(
    page_title="AI Study Pack Generator",
    page_icon="📚",
    layout="wide"
)

# SIDEBAR SETTINGS

with st.sidebar:

    st.header("Application Settings")

    model = st.text_input(
        "Groq Model",
        value=os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-120b"
        )
    )

    st.info("Powered by Groq AI")

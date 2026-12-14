model = st.text_input(
    "Groq Model",
    value=os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-120b"
    )
)

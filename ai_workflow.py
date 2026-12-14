
import os
import json
import re
import time

from groq import Groq


class StudyPackWorkflow:

    def __init__(self, api_key=None, model=None):

        self.api_key = api_key or os.getenv("GROQ_API_KEY")

        if not self.api_key:
            raise ValueError("Groq API key is missing.")

        self.client = Groq(api_key=self.api_key)

        self.model = model or os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-120b"
        )

        self.context = {}
        self.logs = []


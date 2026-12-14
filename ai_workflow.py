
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
            "GROQ_MODEL", "llama-3.3-70b-versatile"
        )

        self.context = {}
        self.logs = []

    # -----------------------------------------
    # API CALL WITH RETRY AND ERROR HANDLING
    # -----------------------------------------

    def call_ai(self, system_prompt, user_prompt):

        last_error = None

        for attempt in range(3):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": system_prompt
                        },
                        {
                            "role": "user",
                            "content": user_prompt
                        }
                    ],
                    temperature=0.3,
                    max_tokens=8000,
                    response_format={"type": "json_object"}
                )

                result = response.choices[0].message.content

                if not result:
                    raise ValueError("AI returned an empty response.")

                return self.parse_json(result)

            except Exception as e:
                last_error = e

                if attempt < 2:
                    time.sleep(2 ** attempt)

        raise RuntimeError(
            f"AI API failed after 3 attempts: {last_error}"
        )

    # -----------------------------------------
    # JSON PARSER
    # -----------------------------------------

    @staticmethod
    def parse_json(response):

        cleaned = response.strip()

        cleaned = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            cleaned,
            flags=re.IGNORECASE
        )

        try:
            return json.loads(cleaned)

        except json.JSONDecodeError:
            start = cleaned.find("{")
            end = cleaned.rfind("}")

            if start != -1 and end > start:
                return json.loads(cleaned[start:end + 1])

            raise ValueError("AI returned invalid JSON.")

    # -----------------------------------------
    # STAGE LOGGING
    # -----------------------------------------

    def log_stage(self, stage, status, message=""):

        self.logs.append({
            "stage": stage,
            "status": status,
            "message": message
        })

    # -----------------------------------------
    # STAGE 1: PLANNING AGENT
    # -----------------------------------------

    def planning_agent(self):

        self.log_stage(
            "Planning Agent", "Running",
            "Analyzing learning requirements."
        )

        prompt = f"""
        Create a personalized educational study plan.

        STUDENT REQUIREMENTS:
        {json.dumps(self.context["input"], ensure_ascii=False)}

        Return valid JSON with this structure:

        {{
            "topic_overview": "",
            "learning_objectives": [],
            "key_concepts": [],
            "difficulty_level": "",
            "recommended_sections": [],
            "estimated_study_time": "",
            "teaching_strategy": ""
        }}

        Instructions:
        - Match the student's grade and difficulty.
        - Use the requested language.
        - Make objectives measurable.
        - Organize content logically.
        - Use the uploaded material as a reference if provided.
        """

        result = self.call_ai(
            "You are an expert educational planning agent. Return JSON only.",
            prompt
        )

        self.context["plan"] = result

        self.log_stage(
            "Planning Agent", "Completed",
            "Study plan created successfully."
        )

        return result

    # -----------------------------------------
    # STAGE 2: CONTENT GENERATION AGENT
    # -----------------------------------------

    def content_agent(self):

        self.log_stage(
            "Content Generation Agent", "Running",
            "Generating educational content."
        )

        prompt = f"""
        Generate comprehensive personalized study content.

        STUDENT INPUT:
        {json.dumps(self.context["input"], ensure_ascii=False)}

        APPROVED STUDY PLAN:
        {json.dumps(self.context["plan"], ensure_ascii=False)}

        Return JSON:

        {{
            "title": "",
            "introduction": "",
            "study_notes": [
                {{
                    "heading": "",
                    "explanation": "",
                    "examples": []
                }}
            ],
            "key_takeaways": [],
            "important_definitions": [
                {{
                    "term": "",
                    "definition": ""
                }}
            ],
            "flashcards": [
                {{
                    "question": "",
                    "answer": ""
                }}
            ]
        }}

        Requirements:
        - Explain concepts according to the student's grade.
        - Include relevant examples.
        - Cover all learning objectives.
        - Avoid unnecessary complexity.
        - Keep content accurate and organized.
        - Use the requested language.
        - Do not invent facts from uploaded material.
        """

        result = self.call_ai(
            "You are an expert educational content generation agent. Return JSON only.",
            prompt
        )

        self.context["content"] = result

        self.log_stage(
            "Content Generation Agent", "Completed",
            "Study notes and flashcards generated."
        )

        return result

    # -----------------------------------------
    # STAGE 3: ASSESSMENT AGENT
    # -----------------------------------------

    def assessment_agent(self):

        self.log_stage(
            "Assessment Agent", "Running",
            "Preparing assessment questions."
        )

        prompt = f"""
        Create an assessment based on the generated study content.

        STUDENT REQUIREMENTS:
        {json.dumps(self.context["input"], ensure_ascii=False)}

        STUDY PLAN:
        {json.dumps(self.context["plan"], ensure_ascii=False)}

        STUDY CONTENT:
        {json.dumps(self.context["content"], ensure_ascii=False)}

        Return JSON:

        {{
            "mcqs": [
                {{
                    "question": "",
                    "options": ["", "", "", ""],
                    "correct_answer": "",
                    "explanation": ""
                }}
            ],
            "short_questions": [
                {{
                    "question": "",
                    "answer": ""
                }}
            ],
            "long_questions": [
                {{
                    "question": "",
                    "answer": ""
                }}
            ],
            "practice_exercises": [],
            "answer_key": [],
            "revision_plan": [
                {{
                    "day": "",
                    "topics": [],
                    "activities": []
                }}
            ]
        }}

        Requirements:
        - MCQs must have exactly four options.
        - Only one option should be correct.
        - Questions must match the student's level.
        - Questions must cover the learning objectives.
        - Answers must agree with the study notes.
        - Provide clear explanations for MCQs.
        """

        result = self.call_ai(
            "You are an educational assessment specialist. Return JSON only.",
            prompt
        )

        self.context["assessment"] = result

        self.log_stage(
            "Assessment Agent", "Completed",
            "Assessment and answer key generated."
        )

        return result

    # -----------------------------------------
    # STAGE 4: REVIEW AGENT
    # -----------------------------------------

    def review_agent(self):

        self.log_stage(
            "Review Agent", "Running",
            "Checking content quality."
        )

        prompt = f"""
        Review this complete study pack as an independent
        educational quality assurance expert.

        STUDENT INPUT:
        {json.dumps(self.context["input"], ensure_ascii=False)}

        STUDY PLAN:
        {json.dumps(self.context["plan"], ensure_ascii=False)}

        CONTENT:
        {json.dumps(self.context["content"], ensure_ascii=False)}

        ASSESSMENT:
        {json.dumps(self.context["assessment"], ensure_ascii=False)}

        Evaluate:
        1. Factual accuracy.
        2. Coverage of learning objectives.
        3. Grade-level suitability.
        4. Language quality.
        5. MCQ correctness.
        6. Consistency between questions and answers.
        7. Completeness of study material.
        8. Relevance of revision plan.

        Return JSON:

        {{
            "quality_score": 0,
            "approved": false,
            "strengths": [],
            "issues": [],
            "corrections_required": [],
            "recommendations": []
        }}

        Give a score from 0 to 100.
        Do not approve if significant issues remain.
        """

        result = self.call_ai(
            "You are a strict educational quality reviewer. Return JSON only.",
            prompt
        )

        self.context["review"] = result

        self.log_stage(
            "Review Agent", "Completed",
            f"Quality score: {result.get('quality_score', 'N/A')}"
        )

        return result

    # -----------------------------------------
    # STAGE 5: REFINEMENT AGENT
    # -----------------------------------------

    def refinement_agent(self):

        self.log_stage(
            "Refinement Agent", "Running",
            "Improving the study pack."
        )

        prompt = f"""
        Refine and improve the complete study pack using
        the independent review findings.

        ORIGINAL STUDENT INPUT:
        {json.dumps(self.context["input"], ensure_ascii=False)}

        STUDY PLAN:
        {json.dumps(self.context["plan"], ensure_ascii=False)}

        ORIGINAL CONTENT:
        {json.dumps(self.context["content"], ensure_ascii=False)}

        ORIGINAL ASSESSMENT:
        {json.dumps(self.context["assessment"], ensure_ascii=False)}

        REVIEW FINDINGS:
        {json.dumps(self.context["review"], ensure_ascii=False)}

        Correct all identified issues.

        Return the COMPLETE refined study pack in JSON:

        {{
            "title": "",
            "introduction": "",
            "study_notes": [],
            "key_takeaways": [],
            "important_definitions": [],
            "flashcards": [],
            "mcqs": [],
            "short_questions": [],
            "long_questions": [],
            "practice_exercises": [],
            "answer_key": [],
            "revision_plan": [],
            "refinement_summary": []
        }}

        IMPORTANT:
        - Preserve correct original content.
        - Correct inaccurate answers and questions.
        - Maintain the required grade and language.
        - Do not omit any major section.
        - Ensure MCQ answers match their options.
        """

        result = self.call_ai(
            "You are an expert educational content refinement agent. Return JSON only.",
            prompt
        )

        self.context["final_pack"] = result

        self.log_stage(
            "Refinement Agent", "Completed",
            "Final study pack refined successfully."
        )

        return result

    # -----------------------------------------
    # COMPLETE MULTI-STAGE WORKFLOW
    # -----------------------------------------

    def generate_study_pack(self, student_input):

        self.context = {
            "input": student_input
        }

        self.logs = []

        try:
            self.planning_agent()
            self.content_agent()
            self.assessment_agent()
            review = self.review_agent()

            # Refine if quality score is below 90
            # or the reviewer identifies issues.

            score = review.get("quality_score", 0)
            issues = review.get("issues", [])

            if score < 90 or issues or not review.get("approved", False):
                final_pack = self.refinement_agent()

            else:
                final_pack = {
                    **self.context["content"],
                    **self.context["assessment"]
                }

                self.context["final_pack"] = final_pack

                self.log_stage(
                    "Refinement Agent", "Skipped",
                    "Review approved the original content."
                )

            return {
                "success": True,
                "plan": self.context["plan"],
                "content": self.context["content"],
                "assessment": self.context["assessment"],
                "review": self.context["review"],
                "final_pack": final_pack,
                "logs": self.logs
            }

        except Exception as e:

            self.log_stage(
                "Workflow", "Failed", str(e)
            )

            return {
                "success": False,
                "error": str(e),
                "logs": self.logs
            }

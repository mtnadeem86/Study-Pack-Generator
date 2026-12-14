
import streamlit as st
import json
import os
import io

from ai_workflow import StudyPackWorkflow


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AI Study Pack Generator",
    page_icon="📚",
    layout="wide"
)

st.title("📚 AI Study Pack Generator")

st.markdown(
    "### Personalized learning powered by a multi-agent AI workflow"
)

st.write(
    "Generate customized study notes, flashcards, "
    "assessments and revision plans using AI."
)


# ==========================================
# SESSION STATE
# ==========================================

if "result" not in st.session_state:
    st.session_state.result = None

if "workflow_running" not in st.session_state:
    st.session_state.workflow_running = False


# ==========================================
# FILE TEXT EXTRACTION
# ==========================================

def extract_text(uploaded_file):

    if uploaded_file is None:
        return ""

    filename = uploaded_file.name.lower()

    try:

        if filename.endswith(".txt") or filename.endswith(".md"):
            return uploaded_file.getvalue().decode(
                "utf-8", errors="replace"
            )

        elif filename.endswith(".pdf"):

            from pypdf import PdfReader

            reader = PdfReader(uploaded_file)

            return "\n".join(
                page.extract_text() or ""
                for page in reader.pages
            )

        elif filename.endswith(".docx"):

            from docx import Document

            document = Document(uploaded_file)

            return "\n".join(
                paragraph.text
                for paragraph in document.paragraphs
            )

        else:
            raise ValueError("Unsupported file format.")

    except Exception as e:
        raise ValueError(
            f"Could not read uploaded file: {e}"
        )


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.header("⚙️ Application Settings")

    model = st.text_input(
        "Groq Model",
        value=os.getenv(
            "GROQ_MODEL",
            "llama-3.3-70b-versatile"
        )
    )

    st.info(
        "The application uses Groq API for all AI workflow stages."
    )

    st.markdown("---")

    st.markdown("### AI Workflow")

    stages = [
        "1. Planning Agent",
        "2. Content Generation",
        "3. Assessment Agent",
        "4. Review Agent",
        "5. Refinement Agent"
    ]

    for stage in stages:
        st.write("🔹", stage)


# ==========================================
# STUDENT INPUT FORM
# ==========================================

st.header("1. Student Information")

col1, col2 = st.columns(2)

with col1:

    student_name = st.text_input(
        "Student Name (Optional)"
    )

    subject = st.selectbox(
        "Select Subject",
        [
            "Mathematics",
            "Science",
            "English",
            "Computer Science",
            "Physics",
            "Chemistry",
            "Biology",
            "History",
            "Geography",
            "Other"
        ]
    )

    grade = st.selectbox(
        "Grade / Class",
        [
            "Grade 4",
            "Grade 5",
            "Grade 6",
            "Grade 7",
            "Grade 8",
            "Grade 9",
            "Grade 10",
            "Grade 11",
            "Grade 12",
            "University",
            "Other"
        ]
    )

with col2:

    topic = st.text_input(
        "Study Topic",
        placeholder="Example: Fractions, Algebra, Photosynthesis"
    )

    difficulty = st.selectbox(
        "Difficulty Level",
        ["Beginner", "Intermediate", "Advanced"]
    )

    language = st.selectbox(
        "Output Language",
        [
            "English",
            "Urdu",
            "Arabic",
            "French",
            "Spanish"
        ]
    )


# ==========================================
# LEARNING OBJECTIVES
# ==========================================

st.header("2. Learning Requirements")

objectives = st.text_area(
    "Learning Objectives",
    placeholder=(
        "Example:\n"
        "- Understand the concept\n"
        "- Solve related problems\n"
        "- Apply knowledge in practical examples"
    ),
    height=120
)

number_mcqs = st.slider(
    "Number of MCQs",
    min_value=5,
    max_value=30,
    value=10
)

number_flashcards = st.slider(
    "Number of Flashcards",
    min_value=5,
    max_value=30,
    value=10
)

number_short_questions = st.slider(
    "Number of Short Questions",
    min_value=3,
    max_value=20,
    value=5
)


# ==========================================
# STUDY MATERIAL UPLOAD
# ==========================================

st.header("3. Upload Study Material")

uploaded_file = st.file_uploader(
    "Upload PDF, DOCX, TXT or Markdown file",
    type=["pdf", "docx", "txt", "md"]
)

study_material = ""

if uploaded_file:

    try:
        study_material = extract_text(uploaded_file)

        if not study_material.strip():
            st.warning(
                "No readable text was extracted. "
                "Scanned PDFs may require OCR."
            )

        else:
            st.success(
                f"Successfully extracted {len(study_material)} characters."
            )

    except Exception as e:
        st.error(str(e))


# ==========================================
# GENERATE STUDY PACK
# ==========================================

st.markdown("---")

generate = st.button(
    "🚀 Generate Personalized Study Pack",
    type="primary",
    use_container_width=True
)


if generate:

    if not topic.strip():
        st.error("Please enter a study topic.")

    elif not subject:
        st.error("Please select a subject.")

    else:

        # Get API key from Streamlit Secrets or environment

        api_key = st.secrets.get(
            "GROQ_API_KEY",
            os.getenv("GROQ_API_KEY")
        )

        if not api_key:

            st.error(
                "Groq API key not found. "
                "Please configure GROQ_API_KEY."
            )

        else:

            student_input = {

                "student_name": student_name,
                "subject": subject,
                "grade": grade,
                "topic": topic,
                "difficulty": difficulty,
                "language": language,
                "learning_objectives": objectives,
                "number_of_mcqs": number_mcqs,
                "number_of_flashcards": number_flashcards,
                "number_of_short_questions": number_short_questions,
                "study_material": study_material[:25000]
            }

            workflow = None

            try:

                workflow = StudyPackWorkflow(
                    api_key=api_key,
                    model=model
                )

                st.session_state.workflow_running = True

                st.header("4. AI Workflow Execution")

                status = st.empty()
                progress = st.progress(0)

                stage_names = [
                    "Planning Agent",
                    "Content Generation Agent",
                    "Assessment Agent",
                    "Review Agent",
                    "Refinement Agent"
                ]

                with st.spinner(
                    "AI agents are generating your study pack..."
                ):

                    result = workflow.generate_study_pack(
                        student_input
                    )

                logs = result.get("logs", [])

                for index, stage in enumerate(logs):

                    status.write(
                        f"{stage['stage']}: {stage['status']} "
                        f"— {stage['message']}"
                    )

                    progress.progress(
                        min((index + 1) / 5, 1.0)
                    )

                if result["success"]:

                    st.session_state.result = result

                    st.success(
                        "Your personalized study pack is ready!"
                    )

                else:

                    st.error(
                        f"Workflow failed: {result['error']}"
                    )

                st.session_state.workflow_running = False

            except Exception as e:

                st.session_state.workflow_running = False

                st.error(
                    f"Application error: {str(e)}"
                )


# ==========================================
# DISPLAY FINAL STUDY PACK
# ==========================================

result = st.session_state.result

if result:

    pack = result["final_pack"]

    st.markdown("---")

    st.header("5. Your Final Study Pack")

    st.subheader(
        pack.get("title", topic)
    )

    # --------------------------------------
    # STUDY NOTES
    # --------------------------------------

    with st.expander(
        "📖 Study Notes",
        expanded=True
    ):

        st.write(
            pack.get("introduction", "")
        )

        for note in pack.get("study_notes", []):

            st.markdown(
                f"### {note.get('heading', 'Topic')}"
            )

            st.write(
                note.get("explanation", "")
            )

            examples = note.get("examples", [])

            if examples:

                st.markdown("**Examples:**")

                for example in examples:
                    st.write(f"- {example}")

    # --------------------------------------
    # KEY TAKEAWAYS
    # --------------------------------------

    with st.expander("⭐ Key Takeaways"):

        for item in pack.get("key_takeaways", []):
            st.write(f"• {item}")

    # --------------------------------------
    # DEFINITIONS
    # --------------------------------------

    with st.expander("📚 Important Definitions"):

        for item in pack.get("important_definitions", []):

            st.markdown(
                f"**{item.get('term', '')}**"
            )

            st.write(
                item.get("definition", "")
            )

    # --------------------------------------
    # FLASHCARDS
    # --------------------------------------

    with st.expander("🃏 Flashcards"):

        for index, card in enumerate(
            pack.get("flashcards", []), 1
        ):

            st.markdown(
                f"**Card {index}: {card.get('question', '')}**"
            )

            with st.popover("Show Answer"):
                st.write(card.get("answer", ""))

    # --------------------------------------
    # MCQS
    # --------------------------------------

    with st.expander("📝 Multiple Choice Questions"):

        mcqs = pack.get("mcqs", [])

        for index, mcq in enumerate(mcqs, 1):

            st.markdown(
                f"**Q{index}. {mcq.get('question', '')}**"
            )

            options = mcq.get("options", [])

            if len(options) == 4:

                selected = st.radio(
                    "Select your answer",
                    options,
                    key=f"mcq_{index}",
                    index=None
                )

                if selected:

                    if selected == mcq.get("correct_answer"):
                        st.success("Correct answer!")

                    else:
                        st.error("Incorrect answer.")

                    st.info(
                        f"Correct answer: {mcq.get('correct_answer', '')}"
                    )

                    st.caption(
                        mcq.get("explanation", "")
                    )

            else:
                st.warning(
                    "This question does not contain four valid options."
                )

    # --------------------------------------
    # SHORT QUESTIONS
    # --------------------------------------

    with st.expander("✍️ Short Questions"):

        for index, question in enumerate(
            pack.get("short_questions", []), 1
        ):

            st.markdown(
                f"**Q{index}. {question.get('question', '')}**"
            )

            with st.popover("Show Answer"):
                st.write(question.get("answer", ""))

    # --------------------------------------
    # LONG QUESTIONS
    # --------------------------------------

    with st.expander("📄 Long Questions"):

        for index, question in enumerate(
            pack.get("long_questions", []), 1
        ):

            st.markdown(
                f"**Q{index}. {question.get('question', '')}**"
            )

            with st.popover("Show Answer"):
                st.write(question.get("answer", ""))

    # --------------------------------------
    # PRACTICE EXERCISES
    # --------------------------------------

    with st.expander("🎯 Practice Exercises"):

        for exercise in pack.get(
            "practice_exercises", []
        ):
            st.write(f"• {exercise}")

    # --------------------------------------
    # ANSWER KEY
    # --------------------------------------

    with st.expander("✅ Answer Key"):

        st.json(
            pack.get("answer_key", [])
        )

    # --------------------------------------
    # REVISION PLAN
    # --------------------------------------

    with st.expander("📅 Revision Plan"):

        for day in pack.get("revision_plan", []):

            st.markdown(
                f"### {day.get('day', 'Revision Day')}"
            )

            for item in day.get("topics", []):
                st.write(f"• {item}")

            for activity in day.get("activities", []):
                st.write(f"✓ {activity}")

    # --------------------------------------
    # REVIEW REPORT
    # --------------------------------------

    with st.expander("🔍 AI Quality Review"):

        review = result.get("review", {})

        st.metric(
            "AI Quality Score",
            f"{review.get('quality_score', 0)}/100"
        )

        st.write("**Strengths**")

        st.write(
            review.get("strengths", [])
        )

        st.write("**Issues Identified**")

        st.write(
            review.get("issues", [])
        )

        st.write("**Recommendations**")

        st.write(
            review.get("recommendations", [])
        )

    # --------------------------------------
    # WORKFLOW LOG
    # --------------------------------------

    with st.expander("⚙️ Workflow Execution Log"):

        st.json(result.get("logs", []))

    # --------------------------------------
    # DOWNLOAD STUDY PACK
    # --------------------------------------

    st.markdown("---")

    json_data = json.dumps(
        pack,
        ensure_ascii=False,
        indent=4
    )

    st.download_button(
        label="⬇️ Download Study Pack (JSON)",
        data=json_data.encode("utf-8"),
        file_name="personalized_study_pack.json",
        mime="application/json",
        use_container_width=True
    )

    st.success(
        "Study pack generation completed."
    )

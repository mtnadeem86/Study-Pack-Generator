"""Study Pack Generator - run with: streamlit run app.py"""
import os

import streamlit as st
from groq import Groq

from workflow import MODELS, STAGES, StageError, run_workflow

st.set_page_config(page_title="Study Pack Generator", page_icon="📚")


def get_key():
    try:
        return st.secrets["GROQ_API_KEY"]
    except Exception:  # no secrets file, or key missing
        return os.getenv("GROQ_API_KEY", "")


def to_markdown(ctx):
    out = [f"# Study pack: {ctx['profile']['topic']}", "## Objectives"]
    out += [f"- {o}" for o in ctx["plan"]["objectives"]]
    for s in ctx["notes"]["sections"]:
        out += [f"## {s['title']}", s["notes"]]
    out += ["## Summary", ctx["notes"].get("summary", ""), "## Quiz"]
    for i, q in enumerate(ctx["quiz"]["questions"], 1):
        out.append(f"**{i}. {q['question']}**")
        out += [f"- {o}" for o in q["options"]]
    out.append("## Answer key")
    for i, q in enumerate(ctx["quiz"]["questions"], 1):
        out.append(f"{i}. {q['answer']}: {q['explanation']}")
    return "\n\n".join(out)


def generate(ctx, model):
    key = get_key()
    if not key:
        st.error("Add GROQ_API_KEY to Streamlit secrets or your environment.")
        return
    done = sum(k in ctx for _, k, _ in STAGES)
    bar = st.progress(done / len(STAGES))
    with st.status("Building your study pack...") as status:
        def on_stage(name):
            bar.progress(sum(k in ctx for _, k, _ in STAGES) / len(STAGES))
            st.write(f"{name}...")
        try:
            run_workflow(Groq(api_key=key, max_retries=0), model, ctx, on_stage)
        except StageError as e:
            status.update(label="Generation stopped", state="error")
            st.error(str(e))
            return
        bar.progress(1.0)
        status.update(label="Study pack ready", state="complete")


st.title("📚 Study Pack Generator")
st.caption("Planning, content, assessment, review and refinement, one stage at a time.")

with st.sidebar:
    model = st.selectbox("Model", MODELS)
    with st.form("learner"):
        topic = st.text_input("Topic", placeholder="e.g. Photosynthesis")
        level = st.selectbox("Level", ["Beginner", "Intermediate", "Advanced"])
        goal = st.text_area("Your goal or weak areas", max_chars=500)
        minutes = st.slider("Study time (minutes)", 20, 120, 45, 5)
        questions = st.slider("Quiz questions", 3, 8, 5)
        language = st.selectbox("Language", ["English", "Arabic", "Urdu"])
        submitted = st.form_submit_button("Generate study pack", type="primary")

if submitted:
    if not topic.strip():
        st.warning("Enter a topic first.")
    else:
        st.session_state.ctx = {"profile": {
            "topic": topic.strip()[:200], "level": level, "goal": goal,
            "minutes": minutes, "questions": questions, "language": language}}
        st.session_state.run_id = st.session_state.get("run_id", 0) + 1
        generate(st.session_state.ctx, model)

ctx = st.session_state.get("ctx")
if not ctx:
    st.info("Fill in the form on the left, then select Generate study pack.")
    st.stop()

if "refined" not in ctx:
    if st.button("Resume from last completed stage"):
        generate(ctx, model)
    if "refined" not in ctx:
        st.stop()

tabs = st.tabs(["Plan", "Notes", "Quiz", "Review"])

with tabs[0]:
    for o in ctx["plan"]["objectives"]:
        st.markdown(f"- {o}")
    for s in ctx["plan"]["sections"]:
        st.markdown(f"**{s.get('title', '')}** ({s.get('minutes', '?')} min)")

with tabs[1]:
    for s in ctx["notes"]["sections"]:
        st.subheader(s["title"])
        st.markdown(s["notes"])
    st.info(ctx["notes"].get("summary", ""))

with tabs[2]:
    run = st.session_state.run_id
    with st.form(f"quiz{run}"):
        answers = [
            st.radio(f"{i + 1}. {q['question']}", q["options"], index=None, key=f"q{run}_{i}")
            for i, q in enumerate(ctx["quiz"]["questions"])
        ]
        check = st.form_submit_button("Check answers")
    if check:
        qs = ctx["quiz"]["questions"]
        st.metric("Score", f"{sum(a == q['answer'] for a, q in zip(answers, qs))}/{len(qs)}")
        for a, q in zip(answers, qs):
            show = st.success if a == q["answer"] else st.error
            show(f"{q['question']}\n\nAnswer: {q['answer']}. {q['explanation']}")

with tabs[3]:
    st.metric("Draft quality score", f"{ctx['review']['score']}/10")
    for issue in ctx["review"]["issues"]:
        st.markdown(f"- {issue}")
    st.caption("The draft was refined using this feedback." if ctx["refined"]
               else "The draft passed review, so no refinement was needed.")

st.download_button("Download study pack", to_markdown(ctx), "study_pack.md")

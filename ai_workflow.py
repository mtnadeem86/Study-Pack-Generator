"""Multi-stage workflow: plan -> content -> assessment -> review -> refine."""
import json
import time

import groq

MODELS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]
PASS_SCORE = 8

SYSTEM = (
    "You are an expert teacher. Reply with one valid JSON object only, "
    "matching the requested shape. Be accurate and concise."
)


class StageError(Exception):
    """A stage failed after all retries."""


def call_llm(client, model, prompt, validate, retries=4):
    """Call the model, parse and validate JSON, retry recoverable failures."""
    feedback, last = "", "unknown error"
    for attempt in range(retries):
        wait = 2 ** attempt
        try:
            res = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": prompt + feedback},
                ],
                response_format={"type": "json_object"},
                reasoning_effort="low",
                temperature=0.4,
                max_completion_tokens=3000,
            )
            data = json.loads(res.choices[0].message.content)
            validate(data)
            return data
        except (groq.AuthenticationError, groq.PermissionDeniedError,
                groq.NotFoundError) as e:
            raise StageError(f"Check your API key and model: {e}") from e
        except groq.RateLimitError as e:
            last = str(e)
            header = e.response.headers.get("retry-after")
            wait = float(header) if header else 20
            if wait > 90:
                raise StageError(f"Rate limit reached, try later: {e}") from e
        except (groq.APIConnectionError, groq.InternalServerError) as e:
            last = str(e)
        except groq.BadRequestError as e:  # includes failed JSON generation
            last = str(e)
        except groq.APIStatusError as e:  # e.g. 413 request too large
            raise StageError(f"API error {e.status_code}: {e}") from e
        except (ValueError, KeyError, TypeError) as e:
            last = str(e)
            feedback = f"\nYour last reply was invalid ({e}). Fix it."
        if attempt < retries - 1:
            time.sleep(wait)
    raise StageError(f"Failed after {retries} attempts: {last}")


# ---------- validators ----------
def need(cond, msg):
    if not cond:
        raise ValueError(msg)


def check_plan(d):
    need(d.get("objectives") and d.get("sections"), "plan needs objectives and sections")


def check_notes(d):
    need(d.get("sections") and all(s.get("title") and s.get("notes") for s in d["sections"]),
         "each section needs title and notes")


def check_quiz(n):
    def check(d):
        qs = d.get("questions", [])
        need(len(qs) == n, f"exactly {n} questions required")
        for q in qs:
            need(q.get("question") and len(q.get("options", [])) == 4, "4 options required")
            need(q.get("answer") in q["options"], "answer must equal one option")
            need(q.get("explanation"), "explanation required")
    return check


def check_review(d):
    need(isinstance(d.get("score"), (int, float)), "score must be a number")
    need(isinstance(d.get("issues"), list), "issues must be a list")


# ---------- stages: each reads from and writes to the shared context ----------
def profile(ctx):
    return json.dumps(ctx["profile"], ensure_ascii=False)


def plan_stage(client, model, ctx):
    ctx["plan"] = call_llm(client, model, f"""Plan a study pack for this learner: {profile(ctx)}
Use 3-4 sections that fit the study time. Write in the learner's language.
JSON: {{"objectives": [str], "sections": [{{"title": str, "key_points": [str], "minutes": int}}]}}""",
                           check_plan)


def content_stage(client, model, ctx, fixes=""):
    ctx["notes"] = call_llm(client, model, f"""Write study notes.
Learner: {profile(ctx)}
Plan: {json.dumps(ctx['plan'], ensure_ascii=False)}
{fixes}
Each section: about 150 words of Markdown with one worked example.
JSON: {{"sections": [{{"title": str, "notes": str}}], "summary": str}}""", check_notes)


def assessment_stage(client, model, ctx, fixes=""):
    n = ctx["profile"]["questions"]
    ctx["quiz"] = call_llm(client, model, f"""Create {n} multiple-choice questions.
Learner: {profile(ctx)}
Objectives: {json.dumps(ctx['plan']['objectives'], ensure_ascii=False)}
Test only what these notes teach: {json.dumps(ctx['notes'], ensure_ascii=False)}
{fixes}
JSON: {{"questions": [{{"question": str, "options": [4 str], "answer": str, "explanation": str}}]}}
"answer" must be copied exactly from "options".""", check_quiz(n))


def review_stage(client, model, ctx):
    ctx["review"] = call_llm(client, model, f"""Critically review this study pack.
Learner: {profile(ctx)}
Objectives: {json.dumps(ctx['plan']['objectives'], ensure_ascii=False)}
Notes: {json.dumps(ctx['notes'], ensure_ascii=False)}
Quiz: {json.dumps(ctx['quiz'], ensure_ascii=False)}
Check accuracy, level fit, coverage and answer keys. Score 1-10.
JSON: {{"score": int, "issues": [str]}}""", check_review)


def refine_stage(client, model, ctx):
    review = ctx["review"]
    if review["score"] >= PASS_SCORE or not review["issues"]:
        ctx["refined"] = False
        return
    fixes = "Fix these reviewer issues: " + json.dumps(review["issues"], ensure_ascii=False)
    draft = dict(ctx)  # commit only if both calls succeed
    content_stage(client, model, draft, fixes)
    assessment_stage(client, model, draft, fixes)
    ctx.update(notes=draft["notes"], quiz=draft["quiz"], refined=True)


STAGES = [
    ("Planning", "plan", plan_stage),
    ("Content generation", "notes", content_stage),
    ("Assessment", "quiz", assessment_stage),
    ("Review", "review", review_stage),
    ("Refinement", "refined", refine_stage),
]


def run_workflow(client, model, ctx, on_stage):
    """Run pending stages only, so a failed run can resume from its checkpoint."""
    for name, key, stage in STAGES:
        if key in ctx:
            continue
        on_stage(name)
        try:
            stage(client, model, ctx)
        except StageError as e:
            raise StageError(f"{name} stage: {e}") from e
    return ctx

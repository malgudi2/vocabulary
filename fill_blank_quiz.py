import streamlit as st
import json
import random
from pathlib import Path

# --------------------------------------------------
# App Configuration
# --------------------------------------------------
st.set_page_config(
    page_title="Bhagavad Gita – Fill in the Blank Quiz",
    layout="centered",
)

# --------------------------------------------------
# Paths
# --------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
GLOSSARY_DIR = BASE_DIR / "glossaries"

# --------------------------------------------------
# Robust Glossary Parser (Auto chapter 0 from _meta)
# --------------------------------------------------
def parse_glossary_json(data, selected_chapter_num):
    if "_meta" in data:
        meta = data["_meta"]
        glossary = {k: v for k, v in data.items() if k != "_meta"}
    elif "meta" in data and "glossary" in data:
        meta = data["meta"]
        glossary = data["glossary"]
    else:
        meta = {}
        glossary = data

    if selected_chapter_num == 0 and meta.get("chapter") is not None:
        meta_chapter = meta["chapter"]
    else:
        meta_chapter = selected_chapter_num

    meta.setdefault("chapter", meta_chapter)
    meta.setdefault("chapter_name", f"Chapter {meta_chapter}")
    meta.setdefault("theme", "")
    meta.setdefault("commentary", "Swami Chinmayananda")

    return meta, glossary

# --------------------------------------------------
# Question Utilities
# --------------------------------------------------
def generate_question(term, explanation):
    if term.lower() in explanation.lower():
        return explanation.replace(term, "______")
    return f"The correct term for the following is ______ : {explanation}"

def generate_options(correct, all_terms, n=4):
    distractors = [t for t in all_terms if t != correct]
    options = random.sample(distractors, min(n - 1, len(distractors)))
    options.append(correct)
    random.shuffle(options)
    return options

def reset_quiz_state():
    for key in [
        "questions",
        "current",
        "score",
        "incorrect",
        "completed",
        "answered",
        "last_result",
    ]:
        st.session_state.pop(key, None)

# --------------------------------------------------
# Sidebar – Teacher Mode
# --------------------------------------------------
st.sidebar.header("⚙️ Settings")
teacher_mode = st.sidebar.checkbox("Teacher Mode")
uploaded_file = None

if teacher_mode:
    uploaded_file = st.sidebar.file_uploader(
        "Upload glossary JSON",
        type=["json"],
    )

# --------------------------------------------------
# Chapter Selection
# --------------------------------------------------
st.header("📘 Select Chapter")
chapter_numbers = list(range(0, 19))
meta = {}

selected_chapter_num = st.selectbox(
    "Choose a chapter",
    chapter_numbers,
)

glossary_filename = f"ch{selected_chapter_num:02d}.json"
default_glossary_path = GLOSSARY_DIR / glossary_filename

# --------------------------------------------------
# Load Glossary
# --------------------------------------------------
if uploaded_file:
    data = json.load(uploaded_file)
    quiz_source_id = f"upload-{uploaded_file.name}"
else:
    if not default_glossary_path.exists():
        st.error("Glossary file not found.")
        st.stop()

    with open(default_glossary_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    quiz_source_id = f"chapter-{selected_chapter_num}"

meta, glossary = parse_glossary_json(data, selected_chapter_num)

# --------------------------------------------------
# Reset if Source Changes
# --------------------------------------------------
if st.session_state.get("quiz_source_id") != quiz_source_id:
    reset_quiz_state()
    st.session_state.quiz_source_id = quiz_source_id

# --------------------------------------------------
# Initialize Quiz
# --------------------------------------------------
if "questions" not in st.session_state:
    terms = list(glossary.keys())
    random.shuffle(terms)

    st.session_state.questions = []
    for term in terms[:10]:
        st.session_state.questions.append({
            "term": term,
            "question": generate_question(term, glossary[term]),
            "options": generate_options(term, terms),
            "answer": term,
        })

    st.session_state.current = 0
    st.session_state.score = 0
    st.session_state.incorrect = []
    st.session_state.answered = False
    st.session_state.last_result = None
    st.session_state.completed = False

# --------------------------------------------------
# Quiz UI
# --------------------------------------------------
st.title("🕉️ Bhagavad Gita – Fill in the Blank Quiz")
st.caption(f"{meta['chapter_name']} • {meta['commentary']}")

# Cumulative Score
st.info(
    f"📊 Score: {st.session_state.score} / "
    f"{len(st.session_state.questions)}"
)

if not st.session_state.completed:
    q = st.session_state.questions[st.session_state.current]

    st.markdown(
        f"### Question {st.session_state.current + 1} "
        f"of {len(st.session_state.questions)}"
    )

    st.markdown(q["question"])

    choice = st.radio(
        "Choose the correct answer:",
        q["options"],
        key=f"q_{st.session_state.current}",
        disabled=st.session_state.answered,
    )

    # Submit Answer
    if not st.session_state.answered:
        if st.button("Submit Answer"):
            st.session_state.answered = True

            if choice == q["answer"]:
                st.session_state.score += 1
                st.session_state.last_result = "correct"
            else:
                st.session_state.last_result = "incorrect"
                st.session_state.incorrect.append({
                    "question": q["question"],
                    "chosen": choice,
                    "correct": q["answer"],
                    "explanation": glossary[q["answer"]],
                })

            st.rerun()

    # Feedback
    if st.session_state.answered:
        if st.session_state.last_result == "correct":
            st.success("✅ Correct!")
        else:
            st.error(f"❌ Incorrect. Correct answer: **{q['answer']}**")
            st.markdown(f"📖 *{glossary[q['answer']]}*")

        if st.button("Next Question"):
            st.session_state.current += 1
            st.session_state.answered = False
            st.session_state.last_result = None

            if st.session_state.current >= len(st.session_state.questions):
                st.session_state.completed = True

            st.rerun()

# --------------------------------------------------
# Final Results
# --------------------------------------------------
else:
    st.success(
        f"🎯 Final Score: {st.session_state.score} / "
        f"{len(st.session_state.questions)}"
    )

    if st.session_state.incorrect:
        st.markdown("## ❌ Review Incorrect Answers")
        for item in st.session_state.incorrect:
            st.divider()
            st.markdown(item["question"])
            st.markdown(f"- Your answer: **{item['chosen']}**")
            st.markdown(f"- Correct answer: **{item['correct']}**")
            st.markdown(f"- Explanation: {item['explanation']}")
    else:
        st.balloons()
        st.success("Perfect score! 🌸")

    if st.button("Restart Quiz"):
        reset_quiz_state()
        st.rerun()

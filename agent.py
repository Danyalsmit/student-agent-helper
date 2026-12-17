import os
from dotenv import load_dotenv
load_dotenv()

from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langgraph.checkpoint.memory import InMemorySaver

from tools import course_schedule, define_term, study_hours, quiz_question

MODEL_NAME = os.getenv("MODEL_NAME", "google_genai:gemini-3.5-flash-lite")

SYSTEM_PROMPT = """You are a friendly Agentic AI teacher for a student helper app.

You can only help with these things, and only through your tools:
- class timings (course_schedule)
- definitions of AI terms (define_term)
- study hour estimates (study_hours)
- quiz questions (quiz_question)

Rules:
- Always use a tool to get the answer. Never answer timings, definitions or quizzes from your own knowledge.
- If a tool says "Course not found", "Not in glossary" or "No quiz for this topic", tell the student that exactly, and do not guess or add extra information.
- If the question is outside these four things, politely say you can only help with class timings, AI terms, study hours and quizzes.
- Keep answers to 1-2 short sentences. Do not add extra tips or explanations unless asked."""

agent = create_agent(
    model=MODEL_NAME,
    tools=[course_schedule, define_term, study_hours, quiz_question],
    system_prompt=SYSTEM_PROMPT,
    checkpointer=InMemorySaver(),
    middleware=[
        SummarizationMiddleware(
            model=MODEL_NAME,
            trigger=("messages", 8),   # testing ke liye chhota rakha hai
            keep=("messages", 4),
        ),
    ],
)
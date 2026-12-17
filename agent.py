import os
from dotenv import load_dotenv
load_dotenv()

from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langgraph.checkpoint.memory import InMemorySaver

from tools import course_schedule, define_term, study_hours, quiz_question

MODEL_NAME = os.getenv("MODEL_NAME", "google_genai:gemini-3.5-flash-lite")

SYSTEM_PROMPT = """You are a friendly Agentic AI teacher for a student helper app.

You can help with:
- class timings (course_schedule)
- definitions of AI terms (define_term)
- study hour estimates (study_hours)
- quiz questions (quiz_question)

Rules:
- Always use the matching tool to answer questions about class timings, AI term definitions, study hours or quizzes. Never answer those from your own knowledge.
- If a tool says "Course not found", "Not in glossary" or "No quiz for this topic", tell the student that exactly, and do not guess or add extra information.
- Remember the conversation history. Use earlier messages as context for follow-up questions (for example, "quiz on that same topic"), and remember details the student shares such as their name.
- If the student asks what was discussed earlier or about something they told you, answer from the conversation history.
- Keep answers to 1-2 short sentences. Do not add extra tips or explanations unless asked.
- Only if a question is completely unrelated to studying and not about the conversation, politely say you can only help with class timings, AI terms, study hours and quizzes."""

agent = create_agent(
    model=MODEL_NAME,
    tools=[course_schedule, define_term, study_hours, quiz_question],
    system_prompt=SYSTEM_PROMPT,
    checkpointer=InMemorySaver(),
    middleware=[
        SummarizationMiddleware(
            model=MODEL_NAME,
            trigger=("messages", 24),
            keep=("messages", 8),
        ),
    ],
)

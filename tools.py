import random
from langchain.tools import tool

SCHEDULE = {
    "python": "Mon & Wed, 7-9 PM",
    "langchain": "Sat, 3-6 PM",
}

GLOSSARY = {
    "agent": "An LLM that uses tools in a loop",
    "tool": "A function the model can call",
    "middleware": "Code that runs around each step of the agent loop",
    "checkpointer": "Saves the conversation so the agent can remember it",
}

QUIZ = {
    "agent": [
        "What does an agent do after the model asks for a tool?",
        "What is the difference between a model and an agent?",
    ],
    "tool": [
        "How does LangChain know what arguments a tool needs?",
        "Why should a tool have a clear docstring?",
    ],
    "memory": [
        "What is the job of thread_id in LangChain memory?",
        "Why is InMemorySaver not good for production?",
    ],
}


@tool
def course_schedule(course: str) -> str:
    """Get the class timing for a course, e.g. 'python'."""
    return SCHEDULE.get(course.lower(), "Course not found")


@tool
def define_term(term: str) -> str:
    """Explain an AI term in one simple line."""
    return GLOSSARY.get(term.lower(), "Not in glossary")


@tool
def study_hours(topics: int, hours_per_topic: float) -> str:
    """Estimate total study hours for a plan."""
    return f"{topics * hours_per_topic} hours in total"


@tool
def quiz_question(topic: str) -> str:
    """Give one quiz question on a topic like 'agent', 'tool' or 'memory'."""
    questions = QUIZ.get(topic.lower())
    if not questions:
        return f"No quiz for this topic. Available: {', '.join(QUIZ)}"
    return random.choice(questions)
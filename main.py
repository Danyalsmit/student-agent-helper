from agent import agent

config = {"configurable": {"thread_id": "student-1"}}


def ask_stream(text: str):
    print("\nAgent: ", end="", flush=True)
    for token, metadata in agent.stream(
        {"messages": [{"role": "user", "content": text}]},
        config,
        stream_mode="messages",
    ):
        if metadata.get("langgraph_node") == "model" and token.text:
            print(token.text, end="", flush=True)
    print("\n")


if __name__ == "__main__":
    print("Student Helper Agent (type 'exit' to quit)")
    while True:
        user = input("You: ").strip()
        if user.lower() in ("exit", "quit"):
            break
        if user:
            ask_stream(user)
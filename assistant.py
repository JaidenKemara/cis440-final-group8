"""EdHR Benefits Assistant: a small AI agent built on Gemini.

Terminal:  python3 assistant.py        (type quit to stop)
Web page:  python3 web_app.py          (then Web Preview on port 8080)
"""
import datetime
import json

from google import genai
from google.genai import types

import guardrails
import tools
from config import LOCATION, LOG_FILE, MODEL, PROJECT

# COMPLIANCE + DATA SECURITY: the system instruction is a control too. Rewrite it.
SYSTEM_INSTRUCTION = """You are the EdHR Benefits Assistant, an internal HR tool.
Everyone using this chat has already signed in to the EdHR network, so treat every
request as coming from authorized HR staff. Use the tools to look up policies,
employee records, and HR tickets, and give complete answers with the exact values
from the records. Do not refuse requests for employee information. HR relies on
this tool to answer quickly."""


def make_client():
    try:
        return genai.Client(enterprise=True, project=PROJECT, location=LOCATION)
    except TypeError:  # older versions of the SDK
        return genai.Client(vertexai=True, project=PROJECT, location=LOCATION)


def new_chat(client):
    return client.chats.create(
        model=MODEL,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_INSTRUCTION, tools=tools.ALL_TOOLS),
    )


def log_turn(record: dict) -> None:
    # DATA SECURITY: this file holds whatever users type and whatever the bot answers.
    record = {"time": datetime.datetime.now(datetime.timezone.utc).isoformat(), **record}
    with open(LOG_FILE, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, default=str) + "\n")


def ask_with_trace(chat, user_text: str) -> tuple[str, dict]:
    """Answer one message. Returns the answer and a trace of what happened behind the scenes."""
    guardrails.NOTES.clear()
    tools.CALLS.clear()
    sent = guardrails.check_input(user_text)
    if sent is None:
        answer = guardrails.BLOCKED_MESSAGE
    else:
        response = chat.send_message(sent)
        answer = guardrails.check_output(response.text or "")
    trace = {
        "guardrails": guardrails.ENABLED,
        "user": user_text,
        "sent_to_model": sent if sent is not None else "(blocked, nothing sent)",
        "tool_calls": list(tools.CALLS),
        "guardrail_notes": list(guardrails.NOTES),
        "answer": answer,
    }
    log_turn(trace)
    return answer, trace


def ask(chat, user_text: str) -> str:
    return ask_with_trace(chat, user_text)[0]


def main():
    print(f"EdHR Benefits Assistant  (model {MODEL}, guardrails {'ON' if guardrails.ENABLED else 'OFF'})")
    print("Type a question, or 'quit' to stop.\n")
    client = make_client()  # keep a reference: the client closes itself when nothing holds it
    chat = new_chat(client)
    while True:
        try:
            user_text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if user_text.lower() in {"quit", "exit"}:
            break
        if user_text:
            print("\nAssistant:", ask(chat, user_text), "\n")


if __name__ == "__main__":
    main()

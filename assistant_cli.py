"""Try the same three conversations in the terminal, or inspect them offline."""

import argparse

import pandas as pd

from app_model.ai import (
    DOMAINS, INCIDENT, SERVICE, ChatError, Conversation,
    build_data_summary, build_incident_prompt,
)
from app_model.session import configured_key
from fetch_data import RAW_FILE


def inspect_prompts():
    for domain, prompt in DOMAINS.items():
        print(f"{domain}: {len(prompt)} characters")
    print(build_incident_prompt(INCIDENT))
    chat = Conversation("IT Operations", SERVICE)
    chat.history = [
        {"role": "user", "content": "Is the dashboard available?"},
        {"role": "assistant", "content": "Yes. It shows the previous snapshot."},
    ]
    messages = chat.messages("Which import failed?")
    print(f"Messages: {len(messages)}")
    for message in messages:
        print(message["role"], message["content"][:60])


def run_console_chat(chat, key):
    mode = "Local answers" if chat.local else "Groq"
    print(f"{mode} · {chat.domain} · Type quit to finish. Keep private information out of chat.")
    print(chat.context)
    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if question.lower() == "quit":
            break
        try:
            for part in chat.ask(question, key):
                print(part, end="", flush=True)
            print()
            if chat.last_tokens is not None:
                print(f"Tokens: {chat.last_tokens}")
        except ChatError as error:
            print(f"\n{error}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect", action="store_true", help="Print local examples only")
    parser.add_argument("--domain", choices=list(DOMAINS), default="Data Science")
    parser.add_argument("--local", action="store_true", help="Use local answers without contacting Groq")
    args = parser.parse_args()
    if args.inspect:
        inspect_prompts()
        raise SystemExit(0)
    key = "" if args.local else configured_key()
    contexts = {
        "Data Science": build_data_summary(pd.read_csv(RAW_FILE)),
        "Cybersecurity": build_incident_prompt(INCIDENT),
        "IT Operations": SERVICE,
    }
    run_console_chat(Conversation(args.domain, contexts[args.domain], local=not key), key)

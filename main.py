"""
Chalane ka tareeka (apne project folder me khade hokar):
  Terminal 1: llama-server -m <model>.gguf -c 4096 -t 6 --port 8080
  Terminal 2: python /path/to/local-agent/main.py
Python ko usi folder se chalana jiska code dekhna hai, kyunki tools wahi folder dekhte hain.
"""
import os
import sys

# local-agent folder ko import path me daalo, chahe kahin se bhi chalao
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent import Agent  # noqa: E402

if __name__ == "__main__":
    agent = Agent()
    print(f"Project folder: {os.getcwd()}")
    print("Sawal likho. 'exit' se band.")
    while True:
        try:
            q = input("\nTum: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in ("exit", "quit"):
            break
        if not q:
            continue
        try:
            print("\nAgent:", agent.ask(q))
        except Exception as e:
            print(f"\nError: {e}\n(llama-server chal raha hai? port 8080 check karo)")

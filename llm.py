"""
M1: llama-server se baat karne wala chhota client.
Sirf Python standard library. pip install ki zaroorat nahi.
"""
import json
import urllib.request

SERVER_URL = "http://localhost:8080/v1/chat/completions"


def chat(messages, temperature=0.2, timeout=600):
    """messages = [{"role": "user", "content": "..."}, ...]
    Model ka jawab (text) wapas deta hai."""
    body = json.dumps({
        "messages": messages,
        "temperature": temperature,
        "cache_prompt": True,  # same prefix dobara process nahi hoga
    }).encode()
    req = urllib.request.Request(
        SERVER_URL, data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.load(resp)
    return data["choices"][0]["message"]["content"].strip()


if __name__ == "__main__":
    # Test: llama-server chalu rakho, phir: python llm.py
    reply = chat([{"role": "user", "content": "Say hello in one short sentence."}])
    print("Model:", reply)

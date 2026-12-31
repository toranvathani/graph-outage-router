"""Gemini understands the question and words the answer. The graph picks the route."""
import json, os
from google import genai

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

def _ask(key, prompt):
    with genai.Client(api_key=key) as client:
        return (client.models.generate_content(model=MODEL, contents=prompt).text or "").strip()

def match_task(key, question, tasks):
    reply = _ask(key, "Which task matches the question? Reply with its exact name, or NONE.\n"
                 f"Tasks: {json.dumps(list(tasks))}\nQuestion: {json.dumps(question)}")
    name = reply.strip('"`. ')
    return name if name in tasks else None

def explain(key, question, task, route, service):
    facts = {"task": task, "approved_action": route, "service_used": service}
    return _ask(key, "Answer the user in under 60 words using ONLY these facts. "
                "Do not add steps, contacts or causes. If approved_action is null, "
                "say no route is available and to contact support staff.\n"
                f"Facts: {json.dumps(facts)}\nQuestion: {json.dumps(question)}")

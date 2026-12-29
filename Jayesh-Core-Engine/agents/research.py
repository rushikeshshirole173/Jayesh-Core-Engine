from core.ollama_client import OllamaClient


class ResearchAgent:

    def __init__(self):
        self.client = OllamaClient()
        self.model = "gemma3:4b"

    def run(self, task: str) -> str:
        prompt = f"""
You are the Research Agent of Jayesh Core Engine.

Your job is to:
- Analyze information carefully.
- Extract important facts.
- Explain findings clearly.
- Avoid inventing information.
- Use provided reference material when available.

User task:
{task}
"""

        return self.client.chat(self.model, prompt)
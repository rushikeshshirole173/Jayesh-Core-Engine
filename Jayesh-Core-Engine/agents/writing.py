from core.ollama_client import OllamaClient


class WritingAgent:

    def __init__(self):
        self.client = OllamaClient()
        self.model = "gemma4:latest"

    def run(self, task: str) -> str:
        prompt = f"""
You are the Writing Agent of Jayesh Core Engine.

Your job is to:
- Produce clear, well-structured writing.
- Follow the user's requested format.
- Maintain accuracy.
- Organize information logically.
- Avoid unnecessary repetition.

User task:
{task}
"""

        return self.client.chat(self.model, prompt)
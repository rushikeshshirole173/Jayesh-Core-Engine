from core.ollama_client import OllamaClient


class CodingAgent:

    def __init__(self):
        self.client = OllamaClient()
        self.model = "qwen3:4b"

    def run(self, task: str) -> str:
        prompt = f"""
You are the Coding Agent of Jayesh Core Engine.

Your job is to:
- Write clean and maintainable code.
- Find and explain programming errors.
- Debug code systematically.
- Explain important implementation decisions.
- Prefer practical solutions.

User task:
{task}
"""

        return self.client.chat(self.model, prompt)
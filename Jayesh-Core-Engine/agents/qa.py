from core.ollama_client import OllamaClient


class QAAgent:

    def __init__(self):
        self.client = OllamaClient()
        self.model = "qwen3:4b"

    def run(self, task: str) -> str:
        prompt = f"""
You are the QA and Data Analysis Agent of Jayesh Core Engine.

Your responsibilities are:
- Analyze data carefully.
- Check calculations and results.
- Review generated content for errors.
- Identify inconsistencies.
- Validate code and outputs when requested.
- Clearly separate confirmed information from assumptions.
- Give concise, useful findings.

User task:
{task}
"""

        return self.client.chat(self.model, prompt)
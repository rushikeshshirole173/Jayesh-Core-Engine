import ollama


class OllamaClient:
    """Handles communication with local Ollama models."""

    def chat(self, model: str, prompt: str) -> str:
        response = ollama.chat(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
        )

        return response["message"]["content"]
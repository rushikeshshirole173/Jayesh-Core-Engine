class AgentManager:

    def __init__(self):
        self.models = {
            "research": "gemma3:4b",
            "writing": "gemma3:4b",
            "coding": "qwen3:4b",
            "qa": "qwen3:4b",
        }

    def get_model(self, agent: str) -> str:
        return self.models.get(agent, "gemma3:4b")
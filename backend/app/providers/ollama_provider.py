from app.providers.base_model_provider import BaseModelProvider


class OllamaProvider(BaseModelProvider):
    provider_key = "ollama"
    supported_model_types = ("text_model", "vision_model", "embedding_model")

    def generate(self, model_type, task_type, prompt, context=None):
        context = context or {}
        if model_type in {"text_model", "vision_model"}:
            return {
                "provider": self.provider_key,
                "task_type": task_type,
                "text": f"ollama-local-response:{task_type}",
                "context_echo": context,
            }
        if model_type == "embedding_model":
            text = str(context.get("text") or prompt)
            return {
                "provider": self.provider_key,
                "task_type": task_type,
                "embedding": [float(len(text)), float(len(text.split()))],
            }
        raise ValueError(f"unsupported model_type {model_type}")

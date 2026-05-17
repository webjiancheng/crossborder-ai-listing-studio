from app.providers.base_model_provider import BaseModelProvider
from app.providers.provider_registry import OPENROUTER_FREE_MODELS


class OpenRouterProvider(BaseModelProvider):
    provider_key = "openrouter"
    supported_model_types = ("text_model", "vision_model", "image_model")

    def generate(self, model_type, task_type, prompt, context=None):
        return {
            "provider": self.provider_key,
            "task_type": task_type,
            "model_type": model_type,
            "free_models": OPENROUTER_FREE_MODELS,
            "prompt": prompt,
        }

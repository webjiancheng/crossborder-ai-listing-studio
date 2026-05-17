from app.providers.base_model_provider import BaseModelProvider


class GeminiProvider(BaseModelProvider):
    provider_key = "gemini"
    supported_model_types = ("text_model", "vision_model", "image_model", "embedding_model")

    def generate(self, model_type, task_type, prompt, context=None):
        raise NotImplementedError("GeminiProvider is reserved for future integration")

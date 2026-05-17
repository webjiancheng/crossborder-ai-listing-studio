from app.providers.base_model_provider import BaseModelProvider


class GroqProvider(BaseModelProvider):
    provider_key = "groq"
    supported_model_types = ("text_model",)

    def generate(self, model_type, task_type, prompt, context=None):
        raise NotImplementedError("GroqProvider is reserved for future integration")

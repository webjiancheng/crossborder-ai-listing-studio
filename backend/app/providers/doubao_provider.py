from app.providers.base_model_provider import BaseModelProvider


class DoubaoProvider(BaseModelProvider):
    provider_key = "doubao"
    supported_model_types = ("text_model", "vision_model", "image_model")

    def generate(self, model_type, task_type, prompt, context=None):
        raise NotImplementedError("DoubaoProvider is reserved for future integration")

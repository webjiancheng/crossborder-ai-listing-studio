from app.providers.base_model_provider import BaseModelProvider


class ComfyUIProvider(BaseModelProvider):
    provider_key = "comfyui"
    supported_model_types = ("image_model",)

    def generate(self, model_type, task_type, prompt, context=None):
        raise NotImplementedError("ComfyUIProvider is reserved for future integration")

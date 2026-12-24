from google import genai

from config import GOOGLE_API_KEY, MODEL_NAME


class Model:
    """Thin wrapper around the Gemini API that streams text as it is generated."""

    def __init__(self, model_name: str = MODEL_NAME, api_key: str | None = None):
        self.model_name = model_name
        self._api_key = api_key or GOOGLE_API_KEY
        self._client: genai.Client | None = None

    @property
    def client(self):
        # Created on first use so the app can start (and refuse questions)
        # without a key configured.
        if self._client is None:
            if not self._api_key:
                raise RuntimeError("GOOGLE_API_KEY is not set")
            self._client = genai.Client(api_key=self._api_key)
        return self._client

    async def stream(self, prompt: str):
        # Stream the response from the model and yield the chunks as they are generated.
        response = await self.client.aio.models.generate_content_stream(
            model=self.model_name,
            contents=prompt,
        )
        async for chunk in response:
            if chunk.text:
                yield chunk.text


if __name__ == "__main__":
    import asyncio

    async def _demo():
        async for piece in Model().stream("What is the capital of France?"):
            print(piece, end="", flush=True)
        print()

    asyncio.run(_demo())

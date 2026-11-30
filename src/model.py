from google import genai
from config.config import (
    GOOGLE_API_KEY,
    MODEL_NAME,
    MAX_RETRIES,
)

class Model:
    def __init__(self, model_name):
        self.client = genai.Client(api_key=GOOGLE_API_KEY)

    def call_model(self, prompt):
        response = self.client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
        )
        return response.text


messi = Model(MODEL_NAME)
response = messi.call_model("What is the capital of France?")
print(response)
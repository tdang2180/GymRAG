from os import environ
from dotenv import load_dotenv

load_dotenv()

GOOGLE_API_KEY = environ.get("GOOGLE_API_KEY")

MODEL_NAME = "gemma-4-31b-it"
MAX_RETRIES = 3
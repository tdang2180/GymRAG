from os import environ

from dotenv import load_dotenv

load_dotenv()

GOOGLE_API_KEY = environ.get("GOOGLE_API_KEY")
# "gemma-4-31b-it"
MODEL_NAME = "gemini-3.5-flash-lite"

# API limits
MAX_QUESTION_CHARS = 500
RATE_LIMIT_REQUESTS = 10
RATE_LIMIT_WINDOW_SECONDS = 60

NO_ANSWER_MESSAGE = "Can't answer this question due to lack of official information. Consult these attached sources for more information."

# Ingestion
FETCH_USER_AGENT = "GymRAG-research-bot (personal project)"
FETCH_DELAY_SECONDS = 3
FETCH_TIMEOUT_SECONDS = 20

# Under the embedding model's 512-token limit even for legal text, which runs about
# 1.7 tokens per word; the heading is embedded with the chunk too.
MAX_CHUNK_WORDS = 280

# Retrieval
EMBEDDING_MODEL = "microsoft/harrier-oss-v1-0.6b"
# Harrier wants this instruction in front of questions, but not in front of documents.
QUERY_PROMPT = (
    "Instruct: Given a web search query, retrieve relevant passages that answer the query\n"
    "Query: "
)
RETRIEVAL_TOP_K = 5

# RRF (reciprocal rank fusion)
RRF_K = 60  # favors chunks that both search methods agree on (no bias for one method)
# Minimum similarity score for a chunk to be considered relevant
MIN_SIMILARITY = 0.5

# Index kept in memory: rebuilt in the background when older than the TTL.
INDEX_TTL_SECONDS = 6 * 60 * 60
INDEX_RETRY_SECONDS = 5 * 60
WARM_INDEX_ON_STARTUP = environ.get("WARM_INDEX_ON_STARTUP", "true").lower() == "true"

# Evaluation
EVAL_TOP_K = 5

# Frontend origins allowed to call the API (comma-separated), e.g.
# ALLOWED_ORIGINS=https://gymrag.vercel.app,http://localhost:5173
ALLOWED_ORIGINS = [
    # Browsers send the Origin header without a trailing slash, so strip it here.
    origin.strip().rstrip("/")
    for origin in environ.get("ALLOWED_ORIGINS", "http://localhost:5173,https://gym-rag-theta.vercel.app").split(",")
    if origin.strip()
]

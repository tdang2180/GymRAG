# Use the Python 3.12 slim image (leaves out compilers and extras that are not needed)
FROM python:3.12-slim

# Environment variables to print logs, stop writing pycache files and pip cache files, and tells Hugging Face where to cache the embedding model
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/opt/huggingface

# Set the working directory in the container to /app
WORKDIR /app

# Install CPU-only PyTorch first. The default wheel bundles CUDA and is several GB larger,
# and Cloud Run has no GPU. sentence-transformers then sees torch as already installed.
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu

# Copy the requirements.txt file into the container and install the dependencies
COPY requirements.txt .
RUN pip install -r requirements.txt

# Download the embedding model into the image, so a new container starts without fetching ~400 MB from Hugging Face. 
# The name comes from config.py.
COPY config.py .
RUN python -c "from sentence_transformers import SentenceTransformer; from config import EMBEDDING_MODEL; SentenceTransformer(EMBEDDING_MODEL)"
ENV HF_HUB_OFFLINE=1

# Copy the api and rag directories into the container
COPY api ./api
COPY rag ./rag

# Create a non-root user and set it as the default user
RUN useradd --create-home app
USER app

# Cloud Run sets PORT (8080 by default). --proxy-headers makes the rate limiter see
# each visitor's real IP instead of Google's load balancer.
CMD ["sh", "-c", "exec uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8080} --proxy-headers --forwarded-allow-ips='*'"]

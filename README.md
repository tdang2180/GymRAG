# GymRAG

A RAG chatbot (AI assistant) that answers questions with cited sources from gyms’ official 
websites: LA Fitness, Planet Fitness, 24hr Fitness.

> **Note:** The hosted backend API is currently offline to save cost. Run it locally with the instructions below.

## How it works

1. **Ingest:** Parses gyms' web pages for information, splits information into chunks, embeds the chunks with `microsoft/harrier-oss-v1-0.6b`.
2. **Retrieve:** Finds the closest chunk(s) to the user's questions using BM25 keyword search, vector search, and a combined hybrid search.
3. **Augment:** Updates the input prompt with the context chunk(s) and sends to Google Gemini.
3. **Generate:** Google Gemini answers the question with citations.

The backend is FastAPI and the frontend is React + Vite.

Documentation: <a href='https://app.notion.com/p/GymRAG-425e592791008052951fcd8540bf3e68?source=copy_link'>More information on GymRAG</a>

## Requirements

- Python 3.12
- Node.js and npm/pnpm
- A Google API key from [Google AI Studio](https://aistudio.google.com/apikey)

## How to set up the app locally

### Backend
```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

cp .env.example .env
# edit .env and set GOOGLE_API_KEY

uvicorn api.main:app --port 8000
```

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

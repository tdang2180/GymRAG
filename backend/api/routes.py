import logging

from fastapi import APIRouter, Depends
from fastapi.sse import EventSourceResponse, ServerSentEvent

from api.deps import get_index_store, get_model, get_retriever
from api.ratelimit import rate_limit
from api.schemas import AskRequest
from config import WARM_INDEX_ON_STARTUP
from rag import pipeline
from rag.pipeline import TextModel
from rag.retrieval.index import IndexStore
from rag.retrieval.retrieve import Retriever

logger = logging.getLogger("gymrag.api")

router = APIRouter()


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.get("/status")
async def status(store: IndexStore = Depends(get_index_store)):
    """Whether the index is ready. Never starts a build, so it answers right away.

    "building" means the frontend should hold questions until it changes; any other
    state is safe to ask in (a question then builds the index itself if needed).
    """
    state = store.state
    # Before the startup build has begun, the server is about to be "building".
    if state == "idle" and WARM_INDEX_ON_STARTUP:
        state = "building"
    return {"state": state}


@router.post(
    "/ask",
    response_class=EventSourceResponse,
    dependencies=[Depends(rate_limit)],
)
async def ask(
    body: AskRequest,
    retriever: Retriever = Depends(get_retriever),
    model: TextModel = Depends(get_model),
):
    """Stream the answer as server-sent events: sources, token (many), done | error."""
    try:
        async for name, data in pipeline.answer(body.question, retriever, model):
            yield ServerSentEvent(event=name, data=data)
    except Exception:
        # Log the details here; the client only gets a generic message.
        logger.exception("Failed to answer question")
        yield ServerSentEvent(
            event="error", data="Something went wrong. Please try again."
        )

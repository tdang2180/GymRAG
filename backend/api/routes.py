import logging

from fastapi import APIRouter, Depends
from fastapi.sse import EventSourceResponse, ServerSentEvent

from api.deps import get_model, get_retriever
from api.ratelimit import rate_limit
from api.schemas import AskRequest
from rag import pipeline
from rag.pipeline import TextModel
from rag.retrieval.retrieve import Retriever

logger = logging.getLogger("gymrag.api")

router = APIRouter()


@router.get("/health")
async def health():
    return {"status": "ok"}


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

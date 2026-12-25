import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.deps import get_retriever
from api.routes import router
from config import ALLOWED_ORIGINS, WARM_INDEX_ON_STARTUP

# Uvicorn only configures its own loggers, so without this the app's INFO messages
# (such as how long the index took to build) would not show in the server log.
logging.basicConfig(level=logging.WARNING)
logging.getLogger("rag").setLevel(logging.INFO)

logger = logging.getLogger(__name__)


async def _warm_index():
    try:
        await asyncio.to_thread(get_retriever)
    except Exception:
        logger.exception("Could not build the index at startup; the next question will retry")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Build the index in the background so the server starts accepting
    # connections right away; a question that arrives early waits for it.
    warm = asyncio.create_task(_warm_index()) if WARM_INDEX_ON_STARTUP else None
    yield
    if warm is not None:
        warm.cancel()


def create_app():
    app = FastAPI(
        title="GymRAG",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
        lifespan=lifespan,
    )
    # The frontend is hosted on a different domain (Vercel), so the browser
    # needs explicit permission to call this API.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
        expose_headers=["Retry-After"],
    )
    app.include_router(router, prefix="/api")
    return app


app = create_app()

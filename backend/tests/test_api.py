import json

import pytest
from fastapi.testclient import TestClient

from api import routes
from api.deps import get_index_store, get_model, get_retriever
from api.main import app
from api.ratelimit import limiter
from config import MAX_QUESTION_CHARS, NO_ANSWER_MESSAGE
from rag.schema import RetrievedChunk

CHUNK = RetrievedChunk(
    chunk_id="abc123",
    source_url="https://example.com/page",
    heading="Black Card",
    chunk_text="The Black Card costs $29.99 a month.",
)


class FakeRetriever:
    def __init__(self, chunks):
        self.chunks = chunks

    def retrieve(self, question):
        return self.chunks


class FakeModel:
    def __init__(self, pieces=("The Black Card ", "is $29.99 [abc123].")):
        self.pieces = pieces
        self.prompts = []

    async def stream(self, prompt):
        self.prompts.append(prompt)
        for piece in self.pieces:
            yield piece


class ExplodingModel:
    async def stream(self, prompt):
        raise RuntimeError("secret internal detail")
        yield  # makes this an async generator


def parse_events(body: str):
    events = []
    for block in body.strip().split("\n\n"):
        name, data = block.split("\n", 1)
        events.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return events


@pytest.fixture(autouse=True)
def reset():
    limiter.reset()
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app)


def use(retriever, model):
    app.dependency_overrides[get_retriever] = lambda: retriever
    app.dependency_overrides[get_model] = lambda: model


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


class FakeStore:
    def __init__(self, state):
        self.state = state


@pytest.mark.parametrize("state", ["ready", "building", "failed"])
def test_status_reports_the_index_state(client, state):
    app.dependency_overrides[get_index_store] = lambda: FakeStore(state)
    response = client.get("/api/status")
    assert response.status_code == 200
    assert response.json() == {"state": state}


def test_status_is_building_before_the_startup_build_begins(client, monkeypatch):
    app.dependency_overrides[get_index_store] = lambda: FakeStore("idle")
    monkeypatch.setattr(routes, "WARM_INDEX_ON_STARTUP", True)
    assert client.get("/api/status").json() == {"state": "building"}
    monkeypatch.setattr(routes, "WARM_INDEX_ON_STARTUP", False)
    assert client.get("/api/status").json() == {"state": "idle"}


def test_streams_sources_tokens_and_done(client):
    model = FakeModel()
    use(FakeRetriever([CHUNK]), model)

    response = client.post("/api/ask", json={"question": "How much is Black Card?"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["x-accel-buffering"] == "no"

    events = parse_events(response.text)
    assert [name for name, _ in events] == ["sources", "token", "token", "done"]
    assert events[0][1][0]["chunk_id"] == "abc123"
    assert events[0][1][0]["source_url"] == "https://example.com/page"
    assert "".join(d for n, d in events if n == "token") == "The Black Card is $29.99 [abc123]."
    # The model only ever sees the retrieved chunk text.
    assert "$29.99 a month" in model.prompts[0]


def test_no_chunks_skips_the_llm(client):
    model = FakeModel()
    use(FakeRetriever([]), model)

    response = client.post("/api/ask", json={"question": "Who won the 2010 World Cup?"})

    assert parse_events(response.text) == [("token", NO_ANSWER_MESSAGE), ("done", {})]
    assert model.prompts == []


def test_model_failure_becomes_a_generic_error_event(client):
    use(FakeRetriever([CHUNK]), ExplodingModel())

    response = client.post("/api/ask", json={"question": "anything"})

    events = parse_events(response.text)
    assert events[-1][0] == "error"
    assert "secret internal detail" not in response.text


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"question": ""},
        {"question": "   "},
        {"question": "x" * (MAX_QUESTION_CHARS + 1)},
    ],
)
def test_rejects_invalid_questions(client, body):
    use(FakeRetriever([CHUNK]), FakeModel())
    assert client.post("/api/ask", json=body).status_code == 422


def test_accepts_question_at_the_limit(client):
    use(FakeRetriever([]), FakeModel())
    response = client.post("/api/ask", json={"question": "x" * MAX_QUESTION_CHARS})
    assert response.status_code == 200


def test_rate_limit(client):
    use(FakeRetriever([]), FakeModel())
    for _ in range(limiter.limit):
        assert client.post("/api/ask", json={"question": "hi"}).status_code == 200

    response = client.post("/api/ask", json={"question": "hi"})
    assert response.status_code == 429
    assert int(response.headers["retry-after"]) >= 1


def test_unknown_api_path_is_404(client):
    assert client.get("/api/nope").status_code == 404


def preflight(client, origin):
    return client.options(
        "/api/ask",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )


def test_cors_allows_configured_origin(client):
    response = preflight(client, "http://localhost:5173")
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_rejects_other_origins(client):
    response = preflight(client, "https://evil.example")
    assert "access-control-allow-origin" not in response.headers

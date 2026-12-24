from typing import Annotated

from pydantic import BaseModel, StringConstraints

from config import MAX_QUESTION_CHARS


class AskRequest(BaseModel):
    question: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_QUESTION_CHARS),
    ]

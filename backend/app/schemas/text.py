"""Checks shared by every free-text input, in bodies and query strings alike."""

from pydantic import AfterValidator
from pydantic_core import PydanticCustomError

NUL = "\x00"


def refuse_nul(text: str) -> str:
    """PLAN §3.0: PostgreSQL text cannot hold NUL (psycopg will not send it), so it is a 400."""
    if NUL in text:
        raise PydanticCustomError("nul_character", "Must not contain a NUL character.")
    return text


# Add to the Annotated[...] of any text field that reaches the database.
NoNul = AfterValidator(refuse_nul)

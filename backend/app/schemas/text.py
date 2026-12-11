"""Checks shared by every free-text input, in bodies and query strings alike."""

from pydantic import AfterValidator
from pydantic_core import PydanticCustomError

NUL = "\x00"


def is_storable(text: str) -> bool:
    """Whether the database could hold ``text``: no NUL, and valid UTF-8 (no lone surrogates).

    Constrained string fields get the UTF-8 check from pydantic-core and NoNul adds the NUL one;
    this is for plain ``str`` input that is only compared, never stored, such as login fields.
    """
    if NUL in text:
        return False
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def refuse_nul(text: str) -> str:
    """PLAN §3.0: PostgreSQL text cannot hold NUL (psycopg will not send it), so it is a 400."""
    if NUL in text:
        raise PydanticCustomError("nul_character", "Must not contain a NUL character.")
    return text


# Add to the Annotated[...] of any text field that reaches the database.
NoNul = AfterValidator(refuse_nul)

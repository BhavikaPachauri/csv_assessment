import hashlib
import uuid
from typing import Union


# Namespace for deterministic question UUIDs within this system
_QUESTION_NS = uuid.UUID("a1b2c3d4-e5f6-7890-abcd-ef1234567890")


def new_uuid() -> uuid.UUID:
    return uuid.uuid4()


def new_uuid_str() -> str:
    return str(uuid.uuid4())


def deterministic_question_uuid(source_doc_id: Union[str, uuid.UUID], anchor_id: str, name: str) -> uuid.UUID:
    """
    Generates a stable UUID v5 for a question.
    Same doc + anchor + name always produces the same UUID.
    This makes pipeline re-runs idempotent.
    """
    key = f"{source_doc_id}::{anchor_id.strip().lower()}::{name.strip().lower()}"
    return uuid.uuid5(_QUESTION_NS, key)


def file_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

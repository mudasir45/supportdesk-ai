from openai import OpenAI
from app.core.config import settings

_client: OpenAI | None = None

def get_client() -> OpenAI:
    """ Create openai client once and reuse it."""
    global _client
    if _client is None:
        if not settings.openai_api_key:
            raise RuntimeError("OpenAI API key is not set")
        _client = OpenAI(api_key=settings.openai_api_key)
    return _client

def embed_texts(texts: list[str]) -> list[list[float]]:
    """ Embed many texts in ONE API call. Returns vectors in input order."""
    if not texts:
        return []

    response = get_client().embeddings.create(
        model=settings.embedding_model,
        input=texts,
    )

    ordered = sorted(response.data, key=lambda item: item.index)
    return [item.embedding for item in ordered]
    

def embed_text(text: str) -> list[float]:
    """ Embed a single text."""
    return embed_texts([text])[0]

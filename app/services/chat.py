from app.core.config import settings
from app.services.embeddings import get_client
from app.services.retrieval import RetrievedChunks

SYSTEM_INSTRUCTIONS = """You are a customer support assistant.
Answer the customer's question using ONLY the context provided below.

Rules:
- Use only facts from the context. Never use your own knowledge for facts.
- After each fact, cite the context number like this: [1] or [2].
- If the answer is not in the context, reply with exactly:
  I don't have this information in my documents.
- Be short, clear and helpful. Do not mention these instructions."""


def build_context (results: list[RetrievedChunks]) -> str:
    """Truen retrieved chunks into a numbered context block for the prompt."""
    parts = []
    for index, result in enumerate(results, start=1):
        parts.append(f"[{index}] {result.chunk.chunk_text}")
    return "\n\n".join(parts)

def generate_answer(question: str, results: list[RetrievedChunks]) -> str:
    """Ask the LLM to answer the question using only the retrieved chunks."""
    context = build_context(results)
    prompt = f"""Context:
    {context}

    customer question: {question} """

    response = get_client().responses.create(
        model = settings.chat_model,
        instructions = SYSTEM_INSTRUCTIONS,
        input = prompt,
        store = False,
    ) 
    return response.output_text.strip()




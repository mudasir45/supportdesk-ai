# SupportDesk AI

**A multi-tenant RAG customer-support assistant. Each business uploads its own documents, and customers get grounded, cited answers through a chat page or an embeddable widget.**

![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)
![Python](https://img.shields.io/badge/python-3.13-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-009688.svg)
![Next.js](https://img.shields.io/badge/Next.js-black.svg)
![Postgres](https://img.shields.io/badge/Postgres-pgvector-336791.svg)

## Screenshots

The owner desk is at http://localhost:3000. The widget is the same chat, dropped onto another site.

![Chat widget embedded on a website](docs/screenshots/widget.png)

![Business list](docs/screenshots/businesses.png)

Create a business, then open it.

![Documents tab with an embedded file](docs/screenshots/documents.png)

Upload a PDF, TXT, or Markdown file. Chat uses it once the row says **Embedded**.

![Embed snippets](docs/screenshots/embed.png)

Copy an HTML or Next.js snippet from the **Embed** tab.

![Business settings](docs/screenshots/settings.png)

Rename the business, choose how the assistant speaks, or delete the business and everything that belongs to it.

## Features

- **Grounded answers with citations.** Replies come from the business's own documents, and cited sources show the document name.
- **Multi-tenant by design.** Every business has its own documents, knowledge profile, conversations and tickets, and retrieval never crosses businesses.
- **Intent routing.** A single router call separates small talk, capability questions, off-topic requests, ambiguous asks and real business questions, so only the ones that need a document search get one.
- **Honest about gaps.** Answers are marked full, partial or not covered. A question the documents can't answer creates a quiet handoff ticket for the business owner, and customers never see ticket IDs.
- **Stays on topic.** Off-topic requests get a short, friendly redirect that gets shorter if the customer keeps pushing.
- **Multilingual.** The assistant replies in the language of the customer's latest message, including Roman Urdu, regardless of the document's language.
- **Embeddable.** Add the chat to any website with a one-line snippet.
- **Measurable.** A golden-set evaluation harness scores routing, retrieval and answer behavior, so every change can be checked against numbers.

## How it works

```mermaid
flowchart TD
    A[Customer message] --> B{Router}
    B -->|conversation| C[Friendly reply]
    B -->|out of scope| D[Polite redirect]
    B -->|clarify| E[Ask: info or a person?]
    B -->|human request| F[Open handoff ticket]
    B -->|overview| G[Document summaries]
    B -->|business| H[Vector search over chunks]
    G --> I[Grounded answer]
    H --> I
    I --> J{Covered by documents?}
    J -->|yes or partly| K[Answer with sources]
    J -->|no| L[Honest reply + quiet ticket]
```

| Intent | What happens |
| --- | --- |
| `conversation` | A short, natural reply. No document search and no ticket. |
| `overview` | "What can you do?" questions, answered from document summaries and example questions. |
| `out_of_scope` | A polite redirect. Repeated off-topic messages get shorter replies. No ticket. |
| `clarify` | The customer might want facts or a person, so the assistant asks which. No ticket until they choose. |
| `human_request` | An explicit request for a person opens one ticket for the conversation. |
| `business` | The question is embedded and matched against that business's chunks, then answered from them. |

Retrieved text is treated as untrusted data in every prompt.

## Tech stack

| Layer | Technology |
| --- | --- |
| API | FastAPI, SQLModel, Python 3.13 |
| Database | Postgres 17 with pgvector |
| Models | OpenAI for routing, chat and embeddings (`text-embedding-3-small`, 1536 dimensions) |
| Frontend | Next.js (owner dashboard, customer chat, embeddable widget) |
| Infrastructure | Docker Compose, Alembic migrations |

## Quick start

**Requirements:** Docker with Compose, and an OpenAI API key.

```bash
cp .env.example .env        # then add your OpenAI API key to .env
docker compose up --build -d
docker compose exec app alembic upgrade head
```

| Service | URL |
| --- | --- |
| Owner dashboard and customer chat | http://localhost:3000 |
| API | http://localhost:8080 |
| API health | http://localhost:8080/health |
| Adminer (database UI) | http://localhost:8091 |

In Adminer, choose the PostgreSQL server `db` and use the user and database from `.env`.

## Usage

1. Open http://localhost:3000/businesses and create a business.
2. On the **Documents** tab, drop or choose a PDF, TXT or Markdown file to preview it, then click **Upload**. The page shows reading, chunking, embedding and summarising as they happen. Wait until the row shows **Embedded**.
3. Open **Chat**, select the business, and start asking questions.
4. Use the **Embed** tab to copy a snippet that adds a chat button to any website. `test.html` in the repository root is a small page for trying it.
5. The **Tickets** tab lists conversations that need a person. After a handoff, customers can optionally leave an email, and the UI only mentions email if one was saved.

Customers can rate each answer as helpful or not helpful, and that feedback can be exported as candidate test cases for the evaluation set.

If you have documents that were uploaded before knowledge profiles existed, fill them in with:

```bash
docker compose exec app python -m app.scripts.backfill_document_profiles
```

## Configuration

Settings live in `app/core/config.py` and can be overridden with environment variables. The most useful ones:

| Setting | Default | Purpose |
| --- | --- | --- |
| `CHAT_MODEL` | `gpt-4o-mini` | Grounded answers |
| `ROUTER_MODEL` | `gpt-4o-mini` | Intent routing and query rewriting |
| `TALK_MODEL` | `gpt-4o-mini` | Greetings, redirects, clarifying questions, ticket notes |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `500` / `100` | Document chunking (characters) |
| `TICKET_AFTER_MISSES` | `1` | Consecutive unanswered business questions before a ticket is opened |
| `MAX_MESSAGE_LENGTH` | `400` | Maximum characters in a customer message |
| `RATE_LIMIT_IP_PER_MINUTE` | `40` | Chat requests per IP |
| `HYBRID_SEARCH` | `true` | Combine vector search with keyword search |

<details>
<summary>All settings</summary>

| Setting | Default | Purpose |
| --- | --- | --- |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | Document and question vectors |
| `RETRIEVAL_SIMILARITY_FLOOR` | `0.0` | Drops chunks below this cosine similarity |
| `HISTORY_TURNS` | `6` | Prior messages sent to the router |
| `MAX_OUTPUT_TOKENS` | `80` | Cap on short conversational replies |
| `OFF_TOPIC_BRIEF_AFTER` | `2` | Off-topic turns before redirects shrink to one line |
| `SCOPE_STRICTNESS` | `0.4` | Higher values send more messages to `out_of_scope` |
| `OVERVIEW_CHUNKS_PER_DOCUMENT` | `3` | Leading chunks used for overview answers |
| `TICKET_DEDUPE_SIMILARITY` | `0.0` | Merge similar open tickets when above 0 |
| `RATE_LIMIT_CONVERSATION_PER_MINUTE` | `12` | Chat requests per conversation |
| `NEIGHBOR_EXPANSION` | `false` | Include adjacent chunks and diversify the top results |

</details>

## Project structure

```
app/api/            HTTP routes: businesses, documents, chat, tickets, feedback
app/services/rag/   Routing, conversational replies, grounded answers, handoff policy
app/services/       Ingestion, embeddings, vector search, ticket notes
app/db/             SQLModel tables
app/eval/           Evaluation runner
app/scripts/        Reindexing, candidate export, document-profile backfill
migrations/         Alembic revisions
eval/golden/        Golden questions and expected behavior
ui/                 Next.js dashboard, chat and embed widget
```

## Testing and evaluation

Run commands inside the `app` container:

```bash
docker compose exec -w /code -e PYTHONPATH=/code app pytest
docker compose exec app python -m app.eval.run --business <business-slug>
```

The evaluation runs a golden set against the real pipeline and reports behavior accuracy, retrieval hit rate, latency and LLM calls per request. Results are saved so runs can be compared.

## Roadmap

- Reranking of retrieved chunks
- Streaming responses
- Email notifications when the team replies to a ticket
- Per-document chunking presets

## License

Released under the [MIT License](LICENSE).

# SupportDesk AI

SupportDesk AI is a multi-tenant customer-support assistant. Each business uploads its own documents. Customers ask questions in a chat page or an embeddable widget, and answers are grounded in those documents.

When a question is not covered, the assistant can hand it to a person as a ticket. Greetings and unrelated questions stay out of the document search.

## Stack

- API: FastAPI, SQLModel, Python 3.13
- Database: Postgres 17 with pgvector
- Models: OpenAI for chat, routing, and embeddings (`text-embedding-3-small`, 1536 dimensions)
- UI: Next.js

The API, database, Adminer, and UI run together with Docker Compose. Application commands (migrations, tests, the eval) run inside the `app` container.

## Requirements

- Docker with Compose
- An OpenAI API key

## Setup

Copy the example env file and set your OpenAI key. `.env` is gitignored.

```bash
cp .env.example .env
```

`DB_LOCAL=db` is the database hostname on the Compose network. From the host machine the same database is `localhost:5433`.

Start the stack and apply migrations:

```bash
docker compose up --build -d
docker compose exec app alembic upgrade head
```

| Service | URL |
| --- | --- |
| Owner UI and customer chat | http://localhost:3000 |
| API | http://localhost:8080 |
| API health | http://localhost:8080/health |
| Adminer | http://localhost:8091 |

In Adminer, use the PostgreSQL server `db`, the user and database from `.env`, and leave the port empty.

The UI image bakes in `NEXT_PUBLIC_API_URL` (default `http://localhost:8080`) and `NEXT_PUBLIC_UI_ORIGIN` (default `http://localhost:3000`). Change either one in `.env` and rebuild the UI:

```bash
docker compose up --build -d ui
```

## Using it

1. Open http://localhost:3000/businesses and create a business.
2. Upload a PDF, TXT, or Markdown file on that business's Documents tab. The file is split, embedded, and marked ready for search.
3. Open **Chat** and select the business, or use the Embed tab to copy a snippet onto another site.

The embed snippet adds a button that opens `{NEXT_PUBLIC_UI_ORIGIN}/embed/{businessId}`. `test.html` in the repository root is a small page for trying that snippet.

Customer chat keeps the conversation in the browser session. Each assistant reply can be marked helpful or not helpful. Cited sources show the document name.

## How a message is answered

One router call labels the message and rewrites follow-ups into a standalone question, using the business name and the last few turns:

| Intent | What happens |
| --- | --- |
| `conversation` | A short greeting for that business. No document search and no ticket. |
| `out_of_scope` | A polite refusal. No document search and no ticket. |
| `human_request` | The customer asked for a person. One open ticket is created for the conversation. |
| `business` | The question is embedded and matched to that business's processed chunks. |

A business question with matching chunks gets one grounded answer: full, partial, or not in the documents. Partial answers include the covered part and say what is missing. A question the documents do not answer creates a handoff ticket, unless that conversation already has an open one. Retrieved text is treated as untrusted data in the prompt.

The chat response always includes `answer`, `mode`, `conversation_id`, `message_id`, `sources`, `handoff_created`, and `ticket_id`. `mode` is `conversation`, `out_of_scope`, `grounded`, `partial`, or `handoff`.

## Configuration

Optional settings live in `app/core/config.py` and can be overridden from the environment. Defaults:

| Setting | Default | Purpose |
| --- | --- | --- |
| `CHAT_MODEL` | `gpt-4o-mini` | Grounded answers and refusals |
| `ROUTER_MODEL` | `gpt-4o-mini` | Intent and query rewrite |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | Document and question vectors |
| `CHUNK_SIZE` | `500` | Characters per chunk |
| `CHUNK_OVERLAP` | `100` | Overlap between chunks |
| `RETRIEVAL_SIMILARITY_FLOOR` | `0.0` | Drops chunks below this cosine similarity |
| `HISTORY_TURNS` | `6` | Prior messages sent to the router |
| `HYBRID_SEARCH` | `false` | Also search chunk text and merge with vectors |
| `NEIGHBOR_EXPANSION` | `false` | Pull in adjacent chunks and diversify the top results |
| `RERANK_ENABLED` | `false` | Reserved. The reranker is a no-op |

## Layout

```
app/api/            HTTP routes: businesses, documents, chat, feedback
app/services/rag/   Routing, grounded answers, handoff policy
app/services/       Ingestion, embeddings, vector search
app/db/             SQLModel tables
app/eval/           Golden-set runner
app/scripts/        Reindex and candidate export
migrations/         Alembic revisions
eval/golden/        Questions and expected behavior
ui/                 Next.js owner dashboard, chat, and embed widget
```

## License

No license file is included yet. All rights reserved until one is added.

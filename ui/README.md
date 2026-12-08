# SupportDesk UI

Next.js app for business owners and customers. The browser calls the FastAPI API directly. `NEXT_PUBLIC_API_URL` defaults to `http://localhost:8080`.

From the repository root:

```bash
docker compose up --build -d
```

Open http://localhost:3000. Owner pages live under `/businesses`. Drop or choose PDF, TXT, or Markdown on a business's Documents tab to preview, then click Upload. Customer chat is `/chat`. The Embed tab has the snippet for `/embed/{businessId}`. Tickets lists conversations that need a person.

## TODO

There is no authentication. Anyone who can open the UI can create businesses, upload documents, read tickets, and chat.

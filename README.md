# SupportDesk AI

Multi-tenant support assistant. Postgres, the API, and the UI start together:

```bash
docker compose up --build -d
```

- API: http://localhost:8080
- UI: http://localhost:3000
- Adminer: http://localhost:8091

## UI

The owner dashboard is at http://localhost:3000/businesses. Customer chat is at `/chat`.

Each business has an Embed tab with a copy-paste script. The script adds a chat button that opens `{NEXT_PUBLIC_UI_ORIGIN}/embed/{businessId}`. `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_UI_ORIGIN` are build args on the `ui` service. The defaults are `http://localhost:8080` and `http://localhost:3000`. Changing them means rebuilding the UI image.

`test.html` at the repository root is a harness for that snippet.

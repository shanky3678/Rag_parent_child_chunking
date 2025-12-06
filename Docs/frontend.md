# Frontend Notes

## Stack
- React 18 with Vite.
- Minimal state (no Redux) to keep the chat loop simple.

## Layout
- Left: upload panel and document selection (checkboxes scope queries).
- Right: chat-style conversation, answer bubble, and the parent contexts that were sent.
- Token counters: upload panel shows indexed tokens for the last upload; chat area shows prompt/completion totals from the last query.
- Mini dashboard shows totals from the last 50 requests and a recent history list; fed by `GET /logs`.

## API client
`src/api.js` reads `VITE_API_BASE` (defaults to `http://localhost:8000`). It exposes:
- `fetchDocuments()`
- `uploadPdf(file)`
- `query(question, documentIds?)`

## Running
```bash
cd frontend
npm install
npm run dev
```
Default dev server: `http://localhost:5173`.

## Customizing
- Update the chunk description copy in `App.jsx` if you change backend chunk sizes.
- Tweak styling in `src/styles.css`; fonts are loaded via Google Fonts (`Space Grotesk`).

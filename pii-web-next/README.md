# pii-web-next

Standalone web app (Next.js + React) to test the Python `pii-firewall` API step by step.

## Requirements

- Node.js 20.9+
- The Python server for `pii-firewall` running at `http://127.0.0.1:8080`

## Setup

1. Copy `.env.example` to `.env.local`
2. Update `PII_API_BASE_URL` if your Python API runs on a different URL

Default backend URL: `http://127.0.0.1:8080`

Optional settings, both read on the server and never sent to the browser:

| Variable | Use |
|---|---|
| `PLAYGROUND_PASSWORD` | Password for the page and its API routes. Empty: no password |
| `PII_FIREWALL_API_KEY` | Sent to the backend as `x-api-key`. Must match the backend's value |

## Development

```bash
npm install
npm run dev
```

Open: http://127.0.0.1:3010

The app proxies requests to the backend using `PII_API_BASE_URL`, so the backend must be running before you test the UI.

## What it shows

- Original input
- Detected entities
- Anonymized text
- LLM backend call
- LLM response
- Rehydration
- Trace

## Integration

The app does not call Python directly from the browser; it uses internal proxy routes:

- `POST /api/run` -> proxy a `${PII_API_BASE_URL}/api/run`
- `POST /api/forget` -> proxy a `${PII_API_BASE_URL}/api/forget`

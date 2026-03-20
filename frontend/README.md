# Expert Agent Frontend

This frontend is the primary PM workspace for the Expert Agent system.

## Local development

Start the backend on port `8000`, then run:

```bash
npm install
npm run dev
```

The Vite dev server proxies API, health, and webhook calls back to the FastAPI backend.

## Production build

Run:

```bash
npm run build
```

The compiled app is written to `frontend/dist`. When that bundle exists, the FastAPI backend serves it directly. The Docker image builds and includes this bundle automatically.

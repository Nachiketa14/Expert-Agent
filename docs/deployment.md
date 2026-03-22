# Deployment Notes

## Runtime model

The Expert Agent app now has a single primary web runtime:

- FastAPI serves the API and channel webhooks
- the Material frontend is built into `frontend/dist`
- when `frontend/dist/index.html` exists, FastAPI serves the frontend bundle directly

If the frontend bundle is not present, the backend serves a small fallback page that tells the operator how to start the Vite dev server or build the frontend.

## Environment variables

Use [.env.example](/Users/carolynmoore/Library/CloudStorage/OneDrive-WalkerDigitalTableSystems/GitHub/Expert%20Agent/.env.example) as the reference for supported server-side settings:

- `OPENAI_API_KEY`
- `TWILIO_AUTH_TOKEN`
- `TWILIO_ACCOUNT_SID`
- `TWILIO_ACCOUNT_AUTH_TOKEN`
- `JIRA_BASE_URL`
- `JIRA_EMAIL`
- `JIRA_API_TOKEN`
- `JIRA_CUSTOMER_FIELD_ID`
- `CONFLUENCE_BASE_URL`
- `CONFLUENCE_EMAIL`
- `CONFLUENCE_API_TOKEN`
- `WHATSAPP_HISTORY_LIMIT`

## Docker

The Docker image is a multi-stage build:

1. Build the React/Carbon frontend
2. Install Python dependencies
3. Copy the backend, skill assets, docs, and built frontend bundle into the final image

That means the deployed container now reflects the actual PM workspace experience rather than only the backend API.

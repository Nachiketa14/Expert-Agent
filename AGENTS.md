# Repository Standards

This repository inherits the global operating standards from:

- [/Users/carolynmoore/.codex/AGENTS.md](/Users/carolynmoore/.codex/AGENTS.md)

Use the global standards as the default instruction set unless a repository-specific rule below overrides them.

## Repository Purpose

- Build and evolve the Expert Agent as a stateful product discovery, decomposition, and QE-support system.

## Stack And Runtime

- Backend: FastAPI and Python
- Frontend: React, TypeScript, Vite, IBM Carbon
- Storage: SQLite
- Packaging: Docker

Primary commands:

- Production deploy (VM, HTTPS, Nginx): [docs/deployment.md](docs/deployment.md). **Public IP (`https://IP/`):** [docs/deployment-public-ip.md](docs/deployment-public-ip.md), [deploy/nginx-public-ip.conf.example](deploy/nginx-public-ip.conf.example). Shared host: [deploy/nginx-add-to-existing-proxy.conf.example](deploy/nginx-add-to-existing-proxy.conf.example).
- New dedicated EC2: [docs/setup-fresh-ec2.md](docs/setup-fresh-ec2.md).
- Docker image: `docker build -t expert-agent:latest .` or `docker compose up -d` (see [docker-compose.yml](docker-compose.yml))
- Backend tests: `python3 -m pytest`
- Backend compile check: `python3 -m py_compile app/*.py`
- Frontend lint: `npm run lint`
- Frontend build: `npm run build`

## Project-Specific Standards

- Preserve IBM Carbon as the UI system unless explicitly directed otherwise.
- Treat projects, SMEs, sessions, knowledge, artifacts, and source materials as first-class domain objects.
- Keep PM-triggered generation behavior intact for outputs, decomposition, and testing packages.
- Preserve traceability between discovery inputs, structured knowledge, artifacts, and QE outputs.
- Use `CPR` for checkpoint-style commit, push, and rollback updates in this repository.
- Maintain the rollback ledger in [rollback.md](/Users/carolynmoore/Library/CloudStorage/OneDrive-WalkerDigitalTableSystems/GitHub/Expert%20Agent/rollback.md).

## Local Notes

- This repository includes both product-facing artifact generation and internal review workflows.
- Prefer extending the existing shared knowledge and artifact model rather than creating disconnected feature paths.

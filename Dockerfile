FROM 714950922064.dkr.ecr.ap-south-1.amazonaws.com/node-base:22-alpine AS frontend-build

WORKDIR /frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build


FROM 714950922064.dkr.ecr.ap-south-1.amazonaws.com/python-base:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY auth ./auth
COPY business-case-interviewer ./business-case-interviewer
COPY decomposition-skill ./decomposition-skill
COPY docs ./docs
COPY .env.example ./.env.example
COPY --from=frontend-build /frontend/dist ./frontend/dist

EXPOSE 8000

# --proxy-headers: trust X-Forwarded-Proto / Host from Nginx (HTTPS termination).
# --forwarded-allow-ips: Docker bridge gateway is often not 127.0.0.1; * is OK when
# only a trusted reverse proxy on the host can reach this port.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]

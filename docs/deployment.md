# Deployment guide

**Typical URLs**

| Mode | Example | When |
|------|---------|------|
| **Public IP (no DNS)** | **`https://203.0.113.50/`** | Domain does not resolve (`DNS_PROBE_FINISHED_NXDOMAIN`) or you have not set DNS yet. Use **self-signed** TLS (browser warning) — see **[deployment-public-ip.md](deployment-public-ip.md)** and [deploy/nginx-public-ip.conf.example](../deploy/nginx-public-ip.conf.example). |
| **Domain name** | **`https://expert-agent.example.com/`** | DNS **A** record points to the EC2 public IP; Let’s Encrypt via Certbot. |

**New dedicated EC2 (launch → Docker → HTTPS):** [setup-fresh-ec2.md](setup-fresh-ec2.md)

---

## Port 80 does **not** need to be “free”

The other application **should keep** using port **80** (and usually **443**). You are **not** trying to stop it or bind a **second** server on **:80**.

A single reverse proxy (Nginx, Traefik, Caddy, etc.) **listens once** on **0.0.0.0:80** and **0.0.0.0:443**. It routes traffic by **hostname** (`Host` header and TLS **SNI**):

- Existing app → `https://other-example.com` → upstream A  
- Expert Agent → `https://your-hostname-or-ip/` → `http://127.0.0.1:8000` (or `172.17.0.1:8000` from a container)

So **:80 stays busy** with **one** process that serves **many** virtual hosts. Your work is to **add one `server` block** (or equivalent route) for **your domain** (or IP-based `server_name`) on **that same** proxy — see [deploy/nginx-add-to-existing-proxy.conf.example](../deploy/nginx-add-to-existing-proxy.conf.example).

**Why `nginx.service` on the host often fails:** installing a **second**, separate Nginx package tries to **open :80 again**. That conflicts. **Do not** fix this by “freeing” 80; **merge** Expert Agent into the proxy that **already** owns 80/443.

---

## If `nginx.service` is not running (shared VM)

This is **normal** when **another stack already owns port 80**. Systemd’s **`nginx.service`** fails if you try to start a **duplicate** listener on **:80**.

| Situation | What to do |
|-----------|------------|
| You can **edit** the **existing** reverse proxy (same machine) | Add a **`server_name`** for your domain (or IP) there — [HTTPS on a shared VM](#https-on-a-shared-vm) and [nginx-add-to-existing-proxy.conf.example](../deploy/nginx-add-to-existing-proxy.conf.example). |
| You **cannot** change that proxy (policy / vendor / no access) | See [When you cannot change the existing proxy](#when-you-cannot-change-the-existing-proxy). |
| **Nothing** else uses 80 and this host should run only Expert Agent | [HTTPS with standalone host Nginx](#https-with-standalone-host-nginx) and [nginx-expert-agent.conf.example](../deploy/nginx-expert-agent.conf.example). |

**Find who owns 80/443:**

```bash
sudo ss -tlnp | grep -E ':80 |:443 '
docker ps --format 'table {{.Names}}\t{{.Ports}}'
```

If **`nginx.service` is `failed` or `inactive`** but HTTPS still works for other sites, TLS is handled by **another** process — configure **that** one.

---

## What to do (checklist)

1. **DNS (optional if using IP-only)** — **A record** for your hostname → VM **public IPv4**. Skip if you use **`https://PUBLIC_IP/`** only — see [deployment-public-ip.md](deployment-public-ip.md).
2. **AWS security group** — Inbound **22** (SSH), **80**, **443**. Public **8000** optional if the app binds **`127.0.0.1:8000`** only.
3. **On the VM** — Docker (and Compose if you use it).
4. **Clone / pull** — e.g. `/opt/expert-agent`: `git pull origin main`.
5. **Environment** — `cp .env.example .env`, fill secrets, `chmod 600 .env`.
6. **Data** — Persist SQLite: `-v /opt/expert-agent-data:/app/data` or `docker-compose` volume.
7. **Run Expert Agent** — `-p 127.0.0.1:8000:8000` (localhost only), `--env-file .env`, data volume.
8. **HTTPS / reverse proxy** — **If another app already uses 80/443:** merge [nginx-add-to-existing-proxy.conf.example](../deploy/nginx-add-to-existing-proxy.conf.example) into **that** proxy and reload it — **not** a new `nginx.service` on the host. **Dedicated host with domain:** [nginx-expert-agent.conf.example](../deploy/nginx-expert-agent.conf.example). **Dedicated host, IP-only, no DNS:** [nginx-public-ip.conf.example](../deploy/nginx-public-ip.conf.example) + [deployment-public-ip.md](deployment-public-ip.md).
9. **TLS** — Certbot for your **domain**, or **self-signed** / optional LE for **IP** — see [deployment-public-ip.md](deployment-public-ip.md).
10. **Entra** (if used) — SPA redirect URI must match the URL users open (e.g. **`https://YOUR_PUBLIC_IP/`** or **`https://your.domain/`**). Entra may **not** allow bare IPs; use a domain when possible.
11. **Teams relay** (optional) — `teams-relay/` + `TEAMS_RELAY_URL` / `TEAMS_WEBHOOK_SECRET`.

**Repository files:** [.env.example](../.env.example), [Dockerfile](../Dockerfile), [docker-compose.yml](../docker-compose.yml), [deploy/](../deploy/).

---

## Runtime model

- FastAPI serves the API and webhooks; the Vite build is served from `frontend/dist` when present.

---

## Environment variables

See [.env.example](../.env.example). Document your real URL for operators (e.g. **`https://203.0.113.50/`** or **`https://expert-agent.example.com/`**).

| Area | Variables |
|------|-----------|
| Core | `OPENAI_API_KEY` |
| Entra | `ENTRA_TENANT_ID`, `ENTRA_CLIENT_ID`, optional `ENTRA_AUTHORITY`, `ENTRA_API_AUDIENCE`, `ENTRA_API_SCOPE` |
| Teams | `TEAMS_RELAY_URL`, `TEAMS_WEBHOOK_SECRET` |
| Twilio | `TWILIO_*`, `TWILIO_WHATSAPP_FROM` |
| Jira / Confluence | `JIRA_*`, `CONFLUENCE_*` |
| Other | `WHATSAPP_HISTORY_LIMIT`, `APP_VERSION`, `FEEDBACK_*` |

---

## Docker

The [Dockerfile](../Dockerfile) builds the frontend and runs Uvicorn with `--proxy-headers` for HTTPS behind a reverse proxy.

### `docker run` (VM)

```bash
cd /opt/expert-agent
docker build -t expert-agent:latest .

docker run -d --name expert-agent --restart unless-stopped \
  -p 127.0.0.1:8000:8000 \
  --env-file /opt/expert-agent/.env \
  -v /opt/expert-agent-data:/app/data \
  expert-agent:latest
```

### `docker compose` (optional)

```bash
docker compose build
docker compose up -d
```

---

## HTTPS on a shared VM

1. Keep Expert Agent on **`127.0.0.1:8000`** (command above).
2. Copy **[deploy/nginx-add-to-existing-proxy.conf.example](../deploy/nginx-add-to-existing-proxy.conf.example)** into the **running** reverse proxy’s config:
   - **Host Nginx that already works:** e.g. `/etc/nginx/conf.d/20-expert-agent.conf`, then `sudo nginx -t && sudo systemctl reload nginx` **only if that unit is the one bound to 80**.
   - **Nginx inside Docker:** add the file into the **proxy container’s** `conf.d` (volume mount or `docker cp`), then `docker exec <container> nginx -t && docker exec <container> nginx -s reload`.

3. **`proxy_pass` target:** from **inside** a container, `127.0.0.1:8000` is **not** the host. Point upstream at the **host**:
   - Often **`172.17.0.1:8000`** (default Docker bridge gateway). Verify: `docker run --rm alpine ip route | grep default` or check `docker network inspect bridge`.
   - Or add **`extra_hosts: host.docker.internal:host-gateway`** (Compose v2+) and use `http://host.docker.internal:8000` in `upstream expert_agent_app`.

4. **TLS:** run Certbot (or issue certs) **on the same Nginx** that will serve your hostname. Example:

   ```bash
   sudo certbot --nginx -d expert-agent.example.com --email you@company.com --agree-tos
   ```

---

## When you cannot change the existing proxy

If you **must not** edit the reverse proxy that already uses **80/443** (no access, vendor-managed, immutable image), you cannot add a `server_name` there. Options:

| Approach | Idea |
|----------|------|
| **AWS Application Load Balancer** | Put an **ALB** in front of the instance. Listener **443** with **rule** by `Host` header, forward to a **target group** on **port 8000**. The container must listen on **`0.0.0.0:8000`** (not only `127.0.0.1`) so the ALB can reach it; lock down **8000** in the security group. **ACM** can terminate TLS on the ALB. |
| **Second EC2 instance** | Run Expert Agent on a **small** dedicated VM with its **own** public IP / Elastic IP. Use **DNS** or **IP-only** HTTPS per [deployment-public-ip.md](deployment-public-ip.md). |
| **Cloudflare Tunnel** (or similar) | Cloudflare terminates HTTPS and tunnels to `http://127.0.0.1:8000` on the origin; no public **80** on the instance required for that path (follow Cloudflare docs). |
| **Path prefix** (`/expert-agent/`) on the existing site | Theoretically one hostname, two apps under different paths — requires **application** changes (Vite `base`, FastAPI `root_path`) and is **not** supported out of the box in this repo; prefer hostname routing instead. |

The **usual** fix on one VM is still: **one** reverse proxy, **two** hostnames, **no** need to free **80**.

---

## HTTPS with standalone host Nginx

Use this **only** when **no other service** listens on **80** (and you want OS-managed Nginx).

### Debian / Ubuntu

```bash
sudo apt-get update
sudo apt-get install -y nginx certbot python3-certbot-nginx
sudo mkdir -p /etc/nginx/sites-available /etc/nginx/sites-enabled
sudo cp /opt/expert-agent/deploy/nginx-expert-agent.conf.example /etc/nginx/sites-available/expert-agent
# Edit server_name in the file to your domain, then:
sudo ln -sf /etc/nginx/sites-available/expert-agent /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl enable --now nginx
sudo certbot --nginx -d expert-agent.example.com
```

### Amazon Linux 2023 / RHEL-style

```bash
sudo dnf install -y nginx certbot python3-certbot-nginx
sudo cp /opt/expert-agent/deploy/nginx-expert-agent.conf.example /etc/nginx/conf.d/expert-agent.conf
# Edit server_name to your domain
sudo nginx -t && sudo systemctl enable --now nginx
sudo certbot --nginx -d expert-agent.example.com
```

**IP-only (no DNS):** use [nginx-public-ip.conf.example](../deploy/nginx-public-ip.conf.example) and [deployment-public-ip.md](deployment-public-ip.md) instead of Certbot + domain config.

If **`systemctl start nginx` fails** with **address already in use**, **stop** — go back to [HTTPS on a shared VM](#https-on-a-shared-vm) and do **not** force a second listener on 80.

### Entra redirect URI

Register the **exact** HTTPS origin users open (domain or IP, per Entra’s allowed patterns).

---

## Multiple applications on the same VM

See [If nginx.service is not running](#if-nginxservice-is-not-running-shared-vm) and [deploy/nginx-add-to-existing-proxy.conf.example](../deploy/nginx-add-to-existing-proxy.conf.example). Reference: [deploy/nginx-multi-site.example.conf](../deploy/nginx-multi-site.example.conf).

---

## Updates (redeploy)

```bash
cd /opt/expert-agent
git pull origin main
docker compose build --no-cache   # or docker build -t expert-agent:latest .
docker compose up -d
```

Preserve `/opt/expert-agent-data` (or your volume) for SQLite.

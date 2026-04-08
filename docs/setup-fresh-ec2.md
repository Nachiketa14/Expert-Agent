# Step-by-step: Expert Agent on a **new dedicated** EC2 instance

Use this when **only** Expert Agent runs on the box (no other app on port **80**).

---

## Choose how users reach the app

| Option | URL | TLS | Docs |
|--------|-----|-----|------|
| **A — Public IP (simplest)** | **`https://YOUR_PUBLIC_IP/`** | Self-signed (browser warning) | **[deployment-public-ip.md](deployment-public-ip.md)** — use when DNS/domain is **not** set up (`NXDOMAIN`). |
| **B — Domain name** | **`https://expert-agent.example.com/`** | Let’s Encrypt (Certbot) | Edit `server_name` in [nginx-expert-agent.conf.example](../deploy/nginx-expert-agent.conf.example), DNS A record → this instance. |

---

## 1. Create the EC2 instance (AWS console)

1. **EC2** → **Launch instance**.
2. **AMI:** **Amazon Linux 2023** (or Ubuntu 22.04 LTS).
3. **Instance type:** e.g. `t3.small` or `t3.medium`.
4. **Key pair:** download the `.pem`.
5. **Security group** — inbound: **22** (your IP), **80**, **443**.
6. **Storage:** e.g. **30 GiB** `gp3`.
7. **Launch**.

**Elastic IP (recommended):** allocate and associate so the public IP stays fixed.

---

## 2. SSH

```bash
chmod 400 your-key.pem
ssh -i your-key.pem ec2-user@YOUR_PUBLIC_IP
```

---

## 3. Install Docker and Git

**Amazon Linux 2023:**

```bash
sudo dnf update -y
sudo dnf install -y docker git
sudo systemctl enable --now docker
sudo usermod -aG docker ec2-user
```

Log out and SSH back in; verify `docker run --rm hello-world`.

---

## 4. Clone the repository

```bash
sudo mkdir -p /opt/expert-agent
sudo chown ec2-user:ec2-user /opt/expert-agent
cd /opt/expert-agent
git clone https://github.com/walkerdigitaltablesystems/Expert-Agent.git .
```

(Adjust for private repos.)

---

## 5. Environment and data

```bash
cp .env.example .env
nano .env
chmod 600 .env
sudo mkdir -p /opt/expert-agent-data
sudo chown ec2-user:ec2-user /opt/expert-agent-data
```

---

## 6. Build and run the container

```bash
cd /opt/expert-agent
docker build -t expert-agent:latest .

docker run -d \
  --name expert-agent \
  --restart unless-stopped \
  -p 127.0.0.1:8000:8000 \
  --env-file /opt/expert-agent/.env \
  -v /opt/expert-agent-data:/app/data \
  expert-agent:latest

curl -sS http://127.0.0.1:8000/health
```

---

## 7. HTTPS (pick A or B)

### A — Public IP only (no DNS)

Follow **[deployment-public-ip.md](deployment-public-ip.md)** end-to-end:

- Generate self-signed cert for your **public IP**
- Install [deploy/nginx-public-ip.conf.example](../deploy/nginx-public-ip.conf.example)
- Open **`https://YOUR_PUBLIC_IP/`** and accept the browser warning

### B — Domain + Let’s Encrypt

1. DNS **A** record: your hostname → **this** public IP.
2. Install Nginx + Certbot:

```bash
sudo dnf install -y nginx certbot python3-certbot-nginx
sudo cp /opt/expert-agent/deploy/nginx-expert-agent.conf.example /etc/nginx/conf.d/expert-agent.conf
```

3. Edit **`server_name`** in `/etc/nginx/conf.d/expert-agent.conf` to your hostname.
4. `sudo nginx -t && sudo systemctl enable --now nginx && sudo systemctl reload nginx`
5. `sudo certbot --nginx -d your.hostname.example.com`

---

## 8. Entra (optional)

Register redirect URI **exactly** as users open the app, e.g. **`https://YOUR_PUBLIC_IP/`** or **`https://your.domain/`** (Entra may restrict IP-only URIs).

---

## 9. Updates (redeploy)

```bash
cd /opt/expert-agent
git pull origin main
docker build -t expert-agent:latest .
docker stop expert-agent && docker rm expert-agent
docker run -d --name expert-agent --restart unless-stopped \
  -p 127.0.0.1:8000:8000 \
  --env-file /opt/expert-agent/.env \
  -v /opt/expert-agent-data:/app/data \
  expert-agent:latest
```

---

## Reference

- IP-only: [deployment-public-ip.md](deployment-public-ip.md)
- Full deploy: [deployment.md](deployment.md)

# HTTPS using **public IP only** (no working DNS / no domain)

Use this when **`https://your-domain.com` fails with `DNS_PROBE_FINISHED_NXDOMAIN`** (DNS not set up or not propagated). You open the app as:

**`https://YOUR_EC2_PUBLIC_IP/`**  
(example: `https://3.7.115.200/`)

---

## Trade-offs

| Topic | Notes |
|--------|--------|
| **TLS** | A **self-signed** certificate is the usual approach without a domain. Browsers show **“Your connection is not private”** until you proceed (Advanced → Proceed) or install a custom trust. |
| **Let’s Encrypt + IP** | Let’s Encrypt **can** issue certificates for a **public** IP in some setups (`certbot` with IP as `-d`). If that fails on your OS, use self-signed. |
| **Microsoft Entra** | SPA redirect URIs often **must be HTTPS URLs**. **Raw public IPs** may be **rejected** or behave inconsistently in Entra. For sign-in, plan on a **real hostname** later or test without Entra. |
| **Elastic IP** | Attach an **Elastic IP** so the public IP does not change when you stop/start the instance. |

---

## 1. Instance and security group

- Note the instance **Public IPv4** (EC2 console).
- Security group: inbound **22**, **80**, **443** (same as domain-based setup).

---

## 2. Run Expert Agent on localhost

```bash
docker run -d --name expert-agent --restart unless-stopped \
  -p 127.0.0.1:8000:8000 \
  --env-file /opt/expert-agent/.env \
  -v /opt/expert-agent-data:/app/data \
  expert-agent:latest

curl -sS http://127.0.0.1:8000/health
```

---

## 3. Install Nginx

**Amazon Linux 2023:**

```bash
sudo dnf install -y nginx
```

---

## 4. Self-signed certificate (include IP in SAN)

Replace **`1.2.3.4`** with your **public IP**:

```bash
PUBLIC_IP=1.2.3.4
sudo mkdir -p /etc/nginx/ssl

sudo openssl req -x509 -nodes -days 825 -newkey rsa:2048 \
  -keyout /etc/nginx/ssl/expert-agent.key \
  -out /etc/nginx/ssl/expert-agent.crt \
  -subj "/CN=${PUBLIC_IP}" \
  -addext "subjectAltName=IP:${PUBLIC_IP}"
```

If `openssl` errors on `-addext`, use the [legacy SAN config method](https://stackoverflow.com/questions/61922174/openssl-subject-alternative-name) or a newer OpenSSL.

---

## 5. Nginx config

**Remove any older Expert Agent site files** that also define `upstream expert_agent_app` (for example a leftover **`wdts-expert-agent.conf`** from a domain-based attempt). Only **one** definition of that upstream may exist, or use the IP-only example alone (it uses direct `proxy_pass`, no upstream):

```bash
sudo rm -f /etc/nginx/conf.d/wdts-expert-agent.conf
# or: sudo mv /etc/nginx/conf.d/wdts-expert-agent.conf /tmp/wdts-expert-agent.conf.bak
```

Then:

```bash
cd /opt/expert-agent
sudo cp deploy/nginx-public-ip.conf.example /etc/nginx/conf.d/expert-agent.conf
sudo sed -i "s/YOUR_PUBLIC_IP/${PUBLIC_IP}/g" /etc/nginx/conf.d/expert-agent.conf
sudo nginx -t
sudo systemctl enable --now nginx
sudo systemctl reload nginx
```

Open **`https://1.2.3.4/`** (your IP). Accept the browser warning once.

### Certbot / Let’s Encrypt failed with `NXDOMAIN`

That is expected until **DNS** has an **A** record for the domain pointing to this server. For **IP-only** HTTPS, **do not** run Certbot for a domain — use the **self-signed** steps above only.

---

## 6. Optional: Let’s Encrypt for the public IP

Try (replace IP):

```bash
sudo dnf install -y certbot python3-certbot-nginx
sudo certbot certonly --nginx -d 1.2.3.4 --register-unsafely-without-email --agree-tos
```

If Certbot / your CA does not allow IP identifiers, keep the **self-signed** steps above.

---

## 7. `.env` / Entra

- No code change is required for the IP URL; the SPA uses `window.location.origin`.
- For **Entra**, register redirect URI **`https://YOUR_PUBLIC_IP/`** only if the portal allows that exact string; otherwise use a **domain** when DNS is ready.

---

## Files in this repo

- Nginx: [deploy/nginx-public-ip.conf.example](../deploy/nginx-public-ip.conf.example)
- General deploy notes: [deployment.md](deployment.md)
- Fresh EC2: [setup-fresh-ec2.md](setup-fresh-ec2.md)

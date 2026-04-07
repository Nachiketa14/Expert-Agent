# Deploy artifacts

| File | When to use |
|------|-------------|
| **[nginx-public-ip.conf.example](nginx-public-ip.conf.example)** | **`https://PUBLIC_IP/`** only — no DNS; pair with **[docs/deployment-public-ip.md](../docs/deployment-public-ip.md)** (self-signed TLS). |
| [nginx-expert-agent.conf.example](nginx-expert-agent.conf.example) | Dedicated host + **DNS hostname** + Certbot (Let’s Encrypt). |
| **[nginx-add-to-existing-proxy.conf.example](nginx-add-to-existing-proxy.conf.example)** | Another app already owns **:80/:443** — merge into **that** proxy. |
| [nginx-multi-site.example.conf](nginx-multi-site.example.conf) | Second hostname on one Nginx (SNI). |

Full guides: **[docs/deployment.md](../docs/deployment.md)** · **[docs/deployment-public-ip.md](../docs/deployment-public-ip.md)** · **[docs/setup-fresh-ec2.md](../docs/setup-fresh-ec2.md)**

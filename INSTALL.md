# Forja — self-hosted installer (Debian 12)

Forja is a launcher for tokenized real-estate funds on Kadena: from a panel you create a
project, it generates the keys, deploys the `fungible-v2` fund contract, and mounts a per-fund
web portal (presale, NAV, dividends, voting, redemption, ledger). Everything is signed with a
single manager key that stays **encrypted** with a passphrase you choose.

This package is **code only** — it contains no keys, no wallets, no data. Your install generates
its own admin password and its own project keys, isolated from anyone else's.

## Requirements
- A Debian 12 host (LXC container or VPS), root access.
- `python3` and `python3-venv`:
  ```
  apt update && apt install -y python3 python3-venv python3-pip
  ```
- Outbound internet (to reach the Kadena node and install Python deps).

## Install
1. Copy this folder to the host and run:
   ```
   bash install.sh
   ```
   It creates `/opt/forja` (versioned releases + `current`), a Python venv with the deps, the
   `forja` command, and a systemd web service on `0.0.0.0:8091`.
2. **Write down the admin password** it prints once at the end:
   ```
   >>> ADMIN password (shown ONCE): Forja-xxxxxxxx
   ```
   (Only the SHA-256 hash is stored on the server, in `/opt/forja/forja.env`, chmod 600.)

## Access
- **Web (recommended):** put a reverse proxy (e.g. Nginx Proxy Manager) in front of
  `HOST:8091` with TLS, on your own subdomain, and log in with the admin password.
  Internal test without a proxy: `http://HOST_IP:8091`.
- **CLI (optional, local/SSH):** `forja listar` · `forja nuevo <project.json>` ·
  `forja estado <id>` · `forja saldo <k:account>` · `forja grifo <id>` (testnet faucet) ·
  `forja desplegar <id> [--enviar]`. The encryption passphrase is asked via prompt, never as an argument.

## Update / rollback
- Re-run `bash install.sh` with a newer copy: it creates a new release, moves `current`, and
  restarts the services. Your data (`/opt/forja/proyectos`, `/opt/forja/dossiers`) is preserved.
- Rollback: `ln -sfn /opt/forja/releases/<previous> /opt/forja/current && systemctl restart forja-web`.

## Security notes
- The **manager key** of each project is generated in-browser flow, shown once, and stored only
  **encrypted** (Argon2id + XSalsa20-Poly1305) with your project passphrase. Losing the passphrase
  = the key is unrecoverable, by design.
- The admin panel unlocks the signing key **in memory for the session only**; it auto-locks after
  10 minutes of inactivity.
- A read-only **reviewer** password is generated per fund portal, to let others inspect a fund
  without any ability to sign or modify.
- Testnet vs mainnet is selected per project. On testnet the money is play money; for mainnet
  (real value) each project needs its own principal namespace and an external audit before launch.

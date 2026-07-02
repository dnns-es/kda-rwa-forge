# Forja

A launcher for **tokenized real-estate funds (RWA)** on Kadena. From a web panel you create a
project, and Forja generates the keys, deploys a `fungible-v2` fund contract, and mounts a
per-fund web portal (presale, NAV, dividends, on-chain voting, redemption, ledger).

The fund's money lives in a keyless **on-chain custody account**; the manager signs every
operation with a single key that is stored only **encrypted** with a passphrase the manager chooses.

> Status: prototype on the Kadena community fork (testnet for development). Not audited for mainnet.

## What's in here

| File | What it is |
|------|------------|
| `plantilla_fondo.pact` | the fund contract template (`fungible-v2` + whitelist + NAV + custody + dividends + voting + redemption), parametrized with `{{NS}} {{MOD}} {{STABLE}} {{PREC}} {{SYM}}` |
| `plantilla.py` | renders the contract from a project config |
| `cripto.py` | key generation (Ed25519) + encrypt/decrypt the key dossier (Argon2id + XSalsa20-Poly1305) |
| `kadena.py` | Kadena node client (local / send / poll / balance / faucet) |
| `asistente.py` | the launch engine (generate deployer → encrypt → fund → deploy) |
| `forja.py` | command-line launcher (`listar / nuevo / estado / saldo / grifo / desplegar`) |
| `app.py` + `templates_page.py` | the launcher web panel (Blockchain wizard) |
| `portal_app.py` + `portal_templates.py` | the per-fund portal (parametrized from KL1) |
| `portales.py` | mounts a systemd web service per fund |
| `install.sh` / `instalar-remoto.sh` | self-hosted installer (see `INSTALL.md`) |

## Run it

See [`INSTALL.md`](INSTALL.md). One-liner on a Debian 12 host:

```bash
curl -fsSL https://forja.dnns.es/get.sh | bash
```

## Security model

- The manager key is generated, shown **once**, and stored only **encrypted** with the project
  passphrase. Lose the passphrase → the key is unrecoverable, by design.
- The admin panel unlocks the signing key **in memory for the session only**; it auto-locks after
  10 minutes of inactivity.
- A read-only **reviewer** password per portal lets others inspect a fund without any ability to sign.
- No secrets live in this repo — keys and data are generated per install and are git-ignored.

## Feedback

Issues and pull requests welcome — this is meant to be reviewed.

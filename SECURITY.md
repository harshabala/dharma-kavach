# Security Policy

## Reporting a vulnerability

Please report security issues privately through GitHub's
[private vulnerability reporting](https://github.com/harshabala/dharma-kavach/security/advisories/new)
for this repository. Do not open a public issue for a security problem.

Include what you found, how to reproduce it, and the impact you expect. This is a
personal project maintained in spare time, so there is no fixed response time, but
reports are read and acknowledged.

## Threat model

- **Local-first, single-user.** Dharma Kavach is meant to run on the investigator's own
  machine through `docker compose`. It is not built or hardened for multi-user or
  internet-facing deployment.
- **Trusted operator.** Whoever can reach the API on port 8000 is treated as the
  investigator. There are no accounts, roles or per-investigation permissions.
- **Untrusted documents.** Ingested files and URLs are treated as hostile input. URL
  ingest resolves the host, rejects loopback, private, link-local, CGNAT and other
  non-global addresses, pins the connection to the checked address, does not follow
  redirects, only allows ports 80 and 443, and caps downloads and uploads at 50 MB.
- **Model output is not trusted.** No LLM provider is wired in yet; extraction is
  rule-based. The design rule is that model output is stored as a `MODEL_OBSERVATION`
  and never becomes a claim without a verified source passage.
- **Secrets stay local.** Optional provider keys are read from `.env`, which is
  git-ignored. The app starts without any keys.

## Known limitations

These are known and not yet fixed:

- **No authentication on the API (SEC-DK-01, high).** All routes under
  `/api/investigations` accept unauthenticated reads and writes. Anyone who can reach
  port 8000 can read, add to or change investigation data. Until an API key or token
  check is added, do not expose the API beyond `localhost`.
- **Services bind to all interfaces.** `docker-compose.yml` publishes Postgres (5432),
  Redis (6379), the API (8000) and the web app (3000) on all host interfaces, and the
  development defaults use the `kavach`/`kavach` database credentials from
  `.env.example`. On a shared network, bind these ports to `127.0.0.1` and set your
  own credentials in `.env`.
- **Development mode.** The compose stack runs `uvicorn --reload` and `next dev`, with
  source mounted into the containers. It is not a production configuration.
- **Reports are not enforced as strict by default.** The report endpoint can return a
  report that fails citation validation unless `strict=true` is requested.

# Permission-Aware Multi-Tenant RAG

A question-answering app over company documents where each user gets answers only from documents they are allowed to read.

In a basic RAG system, search can pull any document into the LLM's context. Here, permissions are applied **inside the vector search**, so restricted text never reaches the model.

**Stack:** FastAPI · Streamlit · Keycloak · Open Policy Agent (OPA) · Qdrant · Gemini · Docker Compose

## Architecture

```mermaid
flowchart TB
    U([User]) --> UI[Streamlit UI]
    UI -- "1. sign in" --> KC[Keycloak]
    KC -- "2. access token (JWT)" --> UI
    UI -- "3. question + token" --> API[FastAPI]
    API -. "verify signature" .-> KC
    API <-- "4. allow? which filter?" --> OPA[OPA policies]
    API <-- "5. filtered search" --> QD[(Qdrant)]
    API <-- "6. embed and answer" --> GM[Gemini API]
    API -- "7. record decision" --> DB[(SQLite audit log)]
    API -- "8. answer + sources" --> UI
```

## How a question is handled

1. FastAPI verifies the token's signature, issuer, audience and expiry. Tenant, role, department and clearance come only from this token.
2. It checks that the user is not revoked, then asks OPA for a decision and a search filter.
3. The question is embedded, and Qdrant searches only the chunks that match the filter.
4. Gemini answers from the top 4 permitted chunks.
5. Revocation and policy are checked again before and after the model call.
6. The result is written to the audit log and returned with source titles.

If OPA is unavailable, the request is denied (fail closed).

## Access rules

| Role | Ask | Upload | Audit log and revoke |
|---|---|---|---|
| viewer | Yes | No | No |
| editor | Yes | Own department or `general`, up to own clearance | No |
| admin | Yes | Any department, up to own clearance | Own tenant only |

A chunk is searchable only if **all** of these are true:

- It belongs to the user's tenant.
- Its classification is within the user's clearance: `public` (0), `internal` (1), `confidential` (2).
- It is in the user's department or `general`. Admins see all departments in their tenant.

## Quick start

You need Docker Desktop and a Gemini API key.

```bash
cp .env.example .env      # then add your GEMINI_API_KEY
docker compose up -d --build
```

Wait about a minute for Keycloak, then open http://localhost:8501.

If port 8501 is busy, change the frontend mapping in `docker-compose.yml` to `127.0.0.1:8502:8501` and use port 8502.

### Demo users (password: `demo123`)

| User | Tenant | Department | Clearance | Role |
|---|---|---|---|---|
| alice | acme | hr | 2 | admin |
| bob | acme | engineering | 1 | viewer |
| erin | acme | engineering | 2 | editor |
| gina | globex | engineering | 2 | admin |

### Try it

1. As `alice`, upload a text file with department `hr` and classification `internal`.
2. As `bob`, ask about it. The file is not retrieved.
3. As `alice`, ask the same question. The answer cites the file.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/me` | Current user details |
| POST | `/documents` | Upload PDF, TXT or MD (max 2 MB) |
| POST | `/query` | Ask a question |
| GET | `/audit` | Latest 200 audit entries |
| POST | `/revocations` | Revoke or restore a user |

## Tests

Install the OPA binary, then run:

```bash
pip install -r requirements-dev.txt
pytest -v
```

The suite uses a real OPA server, with a fake model and in-memory Qdrant. It covers:

- Cross-tenant, department and clearance isolation
- Privilege escalation
- Forged and expired tokens
- A malicious document trying to widen access
- Revocation during a live session
- OPA being unavailable

GitHub Actions runs the tests on every push and pull request.

## Project layout

```
backend/app/     FastAPI: auth, policy client, retrieval, Gemini, audit
frontend/        Streamlit UI (no security decisions here)
policies/        OPA rules in Rego
keycloak/        Demo realm and its generator script
tests/           Security test suite
```

## Limitations

This is a local demo, not a production deployment.

- It uses password-grant login, Keycloak `start-dev`, plain HTTP and sample passwords.
- Document text and questions are sent to the Gemini API, so use sample data only.
- Revocation is an app-level block list. Role changes in Keycloak apply when the token expires.
- Injection tests show that retrieval stays filtered, not that the model ignores malicious text.
- The SQLite audit log is not tamper-proof.
- Documents cannot yet be deleted or re-classified.

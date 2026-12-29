# Permission-aware multi-tenant RAG

Streamlit → FastAPI (JWT check, OPA decision) → Qdrant pre-filter → Gemini

## Run
1. `cp .env.example .env` and add your Gemini API key.
2. `docker compose up --build`
3. Wait about a minute for Keycloak, then open http://localhost:8501

All demo passwords are `demo123`.

| User | Tenant | Department | Clearance | Role |
|---|---|---|---|---|
| alice | acme | hr | 2 | admin |
| bob | acme | engineering | 1 | viewer |
| erin | acme | engineering | 2 | editor |
| gina | globex | engineering | 2 | admin |

## Test
Install the OPA binary, then `pip install -r requirements-dev.txt && pytest`.

## Layout
`backend/app` API, `frontend` UI, `policies` Rego, `keycloak` realm, `tests` security suite.

## Before any real use
- Demo only: password-grant login, Keycloak `start-dev`, plain HTTP, sample passwords.
- Uploaded text and questions are sent to the Gemini API.
- Revocation is an app-level block list. Role changes in Keycloak apply when the token expires.
- Injection tests prove retrieval stays filtered, not that the model ignores malicious text.
- SQLite audit log is not tamper-proof. No document delete or re-classify yet.

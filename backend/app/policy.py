import os
import httpx

class Policy:
    def __init__(self, url: str | None = None):
        self.url = url or os.getenv("OPA_URL", "http://opa:8181")

    def decide(self, user: dict, action: str, resource: dict | None = None) -> dict:
        try:
            r = httpx.post(f"{self.url}/v1/data/rag/authz/decision", timeout=3,
                           json={"input": {"user": user, "action": action, "resource": resource or {}}})
            r.raise_for_status()
            return r.json()["result"]
        except Exception:
            return {"allow": False, "reason": "policy engine unavailable"}  # fail closed

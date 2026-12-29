import os
from functools import lru_cache
import jwt
from fastapi import Header, HTTPException

ISSUER = os.getenv("OIDC_ISSUER", "http://keycloak:8080/realms/rag")
LEVELS = {"public": 0, "internal": 1, "confidential": 2}

@lru_cache
def _jwks():
    return jwt.PyJWKClient(f"{ISSUER}/protocol/openid-connect/certs")

def signing_key(token: str):
    return _jwks().get_signing_key_from_jwt(token).key

def current_user(authorization: str = Header(default="")) -> dict:
    """Identity comes only from the verified token, never from the request body."""
    try:
        token = authorization.removeprefix("Bearer ")
        c = jwt.decode(token, signing_key(token), algorithms=["RS256"], audience="rag-api",
                       issuer=ISSUER, options={"require": ["exp", "sub"]})
        return {"sub": c["sub"], "username": c["preferred_username"], "tenant": str(c["tenant_id"]),
                "department": str(c["department"]), "clearance": int(c["clearance"]),
                "roles": c.get("realm_access", {}).get("roles", [])}
    except Exception:
        raise HTTPException(401, "Invalid or expired token")

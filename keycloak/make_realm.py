"""Regenerates realm.json (demo users only)."""
import json, pathlib

def mapper(name, kind, **cfg):
    return {"name": name, "protocol": "openid-connect", "protocolMapper": kind,
            "config": {"access.token.claim": "true", **cfg}}

attrs = [mapper(a, "oidc-usermodel-attribute-mapper", **{"user.attribute": a, "claim.name": a, "jsonType.label": "String"})
         for a in ("tenant_id", "department", "clearance")]
users = [("alice", "acme", "hr", 2, "admin"), ("bob", "acme", "engineering", 1, "viewer"),
         ("erin", "acme", "engineering", 2, "editor"), ("gina", "globex", "engineering", 2, "admin")]
profile = {"unmanagedAttributePolicy": "ADMIN_EDIT",
           "attributes": [{"name": n} for n in ("username", "email", "firstName", "lastName")]}
realm = {
    "realm": "rag", "enabled": True,
    "roles": {"realm": [{"name": r} for r in ("viewer", "editor", "admin")]},
    "clients": [{"clientId": "rag-ui", "publicClient": True, "directAccessGrantsEnabled": True,
                 "standardFlowEnabled": False,
                 "protocolMappers": attrs + [mapper("aud", "oidc-audience-mapper", **{"included.custom.audience": "rag-api"})]}],
    "components": {"org.keycloak.userprofile.UserProfileProvider": [{"providerId": "declarative-user-profile",
                   "config": {"kc.user.profile.config": [json.dumps(profile)]}}]},
    "users": [{"username": u, "enabled": True, "emailVerified": True, "email": f"{u}@{t}.test",
               "firstName": u.title(), "lastName": "Demo", "realmRoles": [r],
               "attributes": {"tenant_id": [t], "department": [d], "clearance": [str(c)]},
               "credentials": [{"type": "password", "value": "demo123", "temporary": False}]}
              for u, t, d, c, r in users]}
pathlib.Path(__file__).with_name("realm.json").write_text(json.dumps(realm, indent=2))

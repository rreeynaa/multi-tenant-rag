import io, os
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from pypdf import PdfReader
from qdrant_client import QdrantClient

from .auth import LEVELS, current_user
from .db import DB
from .gemini import Gemini
from .policy import Policy
from .store import Store

class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000)

class Revocation(BaseModel):
    username: str
    revoked: bool = True

def chunk(text, size=1000, overlap=150):
    return [text[i:i + size] for i in range(0, len(text), size - overlap) if text[i:i + size].strip()]

def create_app(ai, store, db, policy) -> FastAPI:
    app = FastAPI(title="Permission-aware RAG")

    def authorize(user, action, resource=None):
        d = {"allow": False, "reason": "access revoked"} if db.is_revoked(user) else policy.decide(user, action, resource)
        if d.get("allow") is not True:
            db.log(user, action, False, resource=resource, reason=d.get("reason", "denied by policy"))
            raise HTTPException(403, "Access denied")
        return d

    @app.get("/me")
    def me(user=Depends(current_user)):
        return user

    @app.post("/documents")
    def upload(file: UploadFile = File(...), department: str = Form(...), classification: str = Form(...),
               user=Depends(current_user)):
        if classification not in LEVELS:
            raise HTTPException(422, "Unknown classification")
        resource = {"department": department, "level": LEVELS[classification]}
        authorize(user, "upload", resource)
        raw = file.file.read(2_000_001)
        if len(raw) > 2_000_000:
            raise HTTPException(413, "File is larger than 2 MB")
        try:
            if file.filename.lower().endswith(".pdf"):
                text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(raw)).pages)
            else:
                text = raw.decode("utf-8")
        except Exception:
            raise HTTPException(422, "Could not read the file. Use PDF or UTF-8 text.")
        parts = chunk(text)
        if not parts:
            raise HTTPException(422, "No text found in the file")
        store.add(ai.embed_docs(file.filename, parts),
                  [{"tenant": user["tenant"], "title": file.filename, "text": p, **resource} for p in parts])
        db.log(user, "upload", True, title=file.filename, chunks=len(parts), **resource)
        return {"chunks": len(parts)}

    @app.post("/query")
    def query(body: Question, user=Depends(current_user)):
        decision = authorize(user, "query")
        docs = store.search(ai.embed_query(body.question), decision["filter"])
        authorize(user, "query")  # access may have been revoked while we were retrieving
        answer = ai.answer(body.question, docs) if docs else "No documents you can access answer this."
        authorize(user, "query")  # and while the model was answering
        db.log(user, "query", True, question=body.question, filter=decision["filter"],
               chunks=[d["id"] for d in docs])
        return {"answer": answer, "sources": sorted({d["title"] for d in docs})}

    @app.get("/audit")
    def audit(user=Depends(current_user)):
        authorize(user, "audit")
        return db.audit(user["tenant"])

    @app.post("/revocations")
    def revoke(body: Revocation, user=Depends(current_user)):
        authorize(user, "revoke")
        db.set_revoked(user["tenant"], body.username, body.revoked)
        db.log(user, "revoke", True, target=body.username, revoked=body.revoked)
        return {"ok": True}

    return app

def build():
    return create_app(Gemini(), Store(QdrantClient(url=os.getenv("QDRANT_URL", "http://qdrant:6333"))),
                      DB(os.getenv("DB_PATH", "/data/app.db")), Policy())

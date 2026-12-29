import uuid
from qdrant_client import QdrantClient, models as m

DIM = 768
NAME = "chunks"

class Store:
    def __init__(self, client: QdrantClient):
        self.q = client
        if not self.q.collection_exists(NAME):
            self.q.create_collection(NAME, vectors_config=m.VectorParams(size=DIM, distance=m.Distance.COSINE))
            self.q.create_payload_index(NAME, "tenant", m.PayloadSchemaType.KEYWORD)
            self.q.create_payload_index(NAME, "department", m.PayloadSchemaType.KEYWORD)
            self.q.create_payload_index(NAME, "level", m.PayloadSchemaType.INTEGER)

    def add(self, vectors: list, payloads: list[dict]):
        self.q.upsert(NAME, [m.PointStruct(id=str(uuid.uuid4()), vector=v, payload=p)
                             for v, p in zip(vectors, payloads)])

    def search(self, vector: list, f: dict, limit: int = 4) -> list[dict]:
        must = [m.FieldCondition(key="tenant", match=m.MatchValue(value=f["tenant"])),
                m.FieldCondition(key="level", range=m.Range(lte=f["max_level"]))]
        if f["departments"] is not None:
            must.append(m.FieldCondition(key="department", match=m.MatchAny(any=f["departments"])))
        hits = self.q.query_points(NAME, query=vector, query_filter=m.Filter(must=must), limit=limit).points
        return [{"id": str(h.id), **h.payload} for h in hits]

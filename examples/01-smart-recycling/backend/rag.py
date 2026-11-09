import os
from functools import lru_cache
from pathlib import Path
import chromadb
from sentence_transformers import SentenceTransformer

PATH = os.getenv("VECTOR_DB_PATH", str(Path(__file__).resolve().parent.parent / "rag" / "vector_db"))


@lru_cache(maxsize=1)
def _embedder():
    return SentenceTransformer("all-MiniLM-L6-v2", device="cpu")


@lru_cache(maxsize=1)
def _collection():
    return chromadb.PersistentClient(path=PATH).get_collection("recycling")


def retrieve(question, k=4):
    emb = _embedder().encode([question], normalize_embeddings=True).tolist()
    r = _collection().query(query_embeddings=emb, n_results=k)
    return [{"text": t, "source": m["source"], "distance": d}
            for t, m, d in zip(r["documents"][0], r["metadatas"][0], r["distances"][0])]

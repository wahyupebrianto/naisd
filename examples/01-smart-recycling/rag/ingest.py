"""Langkah 6b: extract -> chunk -> embed -> ChromaDB (rag/vector_db)."""
import re
from pathlib import Path
import chromadb
from bs4 import BeautifulSoup
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

HERE = Path(__file__).parent
RAW = HERE / "documents" / "raw"


def extract(p):
    if p.suffix == ".pdf":
        return " ".join((pg.extract_text() or "") for pg in PdfReader(p).pages)
    if p.suffix in {".html", ".htm"}:
        soup = BeautifulSoup(p.read_text(errors="ignore"), "html.parser")
        for t in soup(["script", "style", "nav", "header", "footer", "aside"]):
            t.decompose()
        return (soup.find("main") or soup.body or soup).get_text(" ")
    return p.read_text(errors="ignore")


def chunk(text, size=180, overlap=40):
    w = re.sub(r"\s+", " ", text).split()
    chunks = [" ".join(w[i:i + size]) for i in range(0, len(w), size - overlap)]
    return [c for c in chunks if len(c.split()) >= 20]


if __name__ == "__main__":
    model = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")
    client = chromadb.PersistentClient(path=str(HERE / "vector_db"))
    try:
        client.delete_collection("recycling")
    except Exception:
        pass
    col = client.create_collection("recycling")
    for p in sorted(RAW.glob("*")):
        if p.suffix not in {".pdf", ".html", ".htm", ".txt"}:
            continue
        chunks = chunk(extract(p))
        if not chunks:
            continue
        emb = model.encode(chunks, normalize_embeddings=True).tolist()  # normalized -> L2 ranking == cosine ranking
        col.add(ids=[f"{p.stem}-{i}" for i in range(len(chunks))], documents=chunks,
                embeddings=emb, metadatas=[{"source": p.name}] * len(chunks))
        print(f"{p.name}: {len(chunks)} chunks")
    print("Total chunks di ChromaDB:", col.count())

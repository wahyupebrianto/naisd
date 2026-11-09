import json
import os
import re
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")  # harus sebelum import modul lain

from flask import Flask, jsonify, request
from flask_jwt_extended import JWTManager, get_jwt, get_jwt_identity, jwt_required
from PIL import Image, UnidentifiedImageError
from prometheus_flask_exporter import PrometheusMetrics

import auth, classifier, llm, rag
from db import execute, query, generate_id
from metrics import INFER, PRED, RAG

from flask_cors import CORS

app = Flask(__name__)
CORS(app)

app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET", "dev-secret-change-me-please-32chars!!")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # upload maks 5 MB
JWTManager(app)
PrometheusMetrics(app)  # /metrics + metrik HTTP otomatis

SYSTEM = ("You are a recycling assistant. Answer ONLY using the numbered context. "
          "End every factual sentence with its source number in brackets, e.g. [1] or [2]. "
          "If the context lacks the answer, reply: I don't know based on the provided documents. "
          "Reply in the user's language.")


def uid():
    return get_jwt_identity()


@app.post("/api/register")
def register():
    d = request.get_json(silent=True) or {}
    u, p = (d.get("username") or "").strip(), d.get("password") or ""
    if not u or len(p) < 6:
        return jsonify(error="username wajib, password minimal 6 karakter"), 400
    return (jsonify(message="ok"), 201) if auth.register(u, p) else (jsonify(error="username sudah dipakai"), 409)


@app.post("/api/login")
def login():
    d = request.get_json(silent=True) or {}
    token = auth.login((d.get("username") or "").strip(), d.get("password") or "")
    return (jsonify(token=token), 200) if token else (jsonify(error="username/password salah"), 401)


@app.post("/api/predict-image")
@jwt_required()
def predict_image():
    f = request.files.get("image")
    if not f:
        return jsonify(error="field 'image' wajib"), 400
    try:
        img = Image.open(f.stream)
        img.load()
    except (UnidentifiedImageError, OSError):
        return jsonify(error="file bukan gambar yang valid"), 400
    with INFER.time():
        r = classifier.predict(img)
    PRED.labels(r["class"]).inc()
    execute("INSERT INTO predictions(id, user_id, class_name, confidence) VALUES(%s,%s,%s,%s)",
            (generate_id(), uid(), r["class"], r["confidence"]))
    return jsonify(r)


@app.post("/api/chat")
@jwt_required()
def chat():
    q = ((request.get_json(silent=True) or {}).get("question") or "").strip()
    if not q:
        return jsonify(error="'question' wajib"), 400
    with RAG.time():
        hits = rag.retrieve(q)
    context = "\n\n".join(f"[{i + 1}] ({h['source']}) {h['text']}" for i, h in enumerate(hits))
    try:
        answer, _ = llm.ask(SYSTEM, f"Context:\n{context}\n\nQuestion: {q}\n\nEnd each sentence with its citation number, like [1] or [2]:")
    except Exception as e:
        return jsonify(error=f"LLM error: {type(e).__name__}"), 502
        
    # --- LOGIKA FILTER SUMBER BARU ---
    sources = [{"id": i + 1, "source": h["source"], "snippet": h["text"][:200]} for i, h in enumerate(hits)]
    
    # Jika AI menjawab "I don't know", kosongkan sumber agar tidak menampilkan dokumen yang salah
    if "i don't know" in answer.lower():
        sources = []
    else:
        # Cari ID yang disebutkan AI (contoh: [3] -> id 3)
        cited_ids = [int(x) for x in re.findall(r'\[(\d+)\]', answer)]
        if cited_ids:
            sources = [s for s in sources if s["id"] in cited_ids]
        else:
            # Safety net: Jika AI lupa menyitasi angka sama sekali
            answer = answer.rstrip() + "\n\nSumber:\n" + "\n".join(f"[{s['id']}] {s['source']}" for s in sources)
    # ---------------------------------
        
    execute("INSERT INTO conversations(id, user_id, question, answer, sources) VALUES(%s,%s,%s,%s,%s)",
            (generate_id(), uid(), q, answer, json.dumps(sources)))
    return jsonify(answer=answer, sources=sources)


@app.get("/api/history")
@jwt_required()
def history():
    preds = query("SELECT class_name, confidence, created_at FROM predictions WHERE user_id=%s ORDER BY id DESC LIMIT 50", (uid(),))
    chats = query("SELECT question, answer, sources, created_at FROM conversations WHERE user_id=%s ORDER BY id DESC LIMIT 50", (uid(),))
    for c in chats:
        c["sources"] = json.loads(c["sources"] or "[]")
    return jsonify(predictions=preds, conversations=chats)


@app.get("/api/stats")
@jwt_required()
def stats():
    where, args = ("", ()) if get_jwt().get("role") == "admin" else ("WHERE user_id=%s", (uid(),))
    by_class = query(f"SELECT class_name, COUNT(*) AS n, AVG(confidence) AS avg_conf FROM predictions {where} GROUP BY class_name", args)
    chats = query(f"SELECT COUNT(*) AS n FROM conversations {where}", args, one=True)["n"]
    return jsonify(total_predictions=sum(r["n"] for r in by_class), total_chats=chats,
                   by_class=[{"class": r["class_name"], "count": r["n"], "avg_confidence": round(float(r["avg_conf"]), 3)} for r in by_class])


@app.get("/health")
def health():
    try:
        query("SELECT 1")
        db = "up"
    except Exception:
        db = "down"
    return jsonify(status="ok" if db == "up" else "degraded", db=db, model=classifier.cfg["arch"],
                   model_version=classifier.cfg["version"], llm_provider=llm.PROVIDER, llm_model=llm.MODEL)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
# Architecture & API (Summary)

```text
Flutter ──HTTP/JWT──> Flask (backend/run.py)
                        ├─ classifier.py ── PyTorch (MobileNetV2 / SmallCNN)   [Local AI]
                        ├─ rag.py ───────── ChromaDB + MiniLM embedding          [RAG]
                        ├─ llm.py ───────── Local Ollama (default) | OpenAI/Claude/Gemini (optional)   [External AI]
                        ├─ db.py ────────── MySQL (users, predictions, conversations)
                        └─ metrics.py ───── /metrics ──> Prometheus ──> Grafana
```

**Chat Flow:** Question -> Embedding -> ChromaDB top-4 chunks -> Prompt (context + question) -> LLM -> Answer + sources -> MySQL.

| Endpoint | Auth | Description |
|---|---|---|
| POST /api/register, /api/login | - | Login returns `{token}` |
| POST /api/predict-image | JWT | multipart field `image` -> `{class, confidence}` |
| POST /api/chat | JWT | `{question}` -> `{answer, sources}` |
| GET /api/history, /api/stats | JWT | History and statistics (admin sees all users) |
| GET /health, /metrics | - | Status and Prometheus metrics |

**Custom Metrics:** `inference_latency_seconds`, `rag_latency_seconds`, `llm_latency_seconds{provider}`,
`llm_errors_total{provider}`, `llm_tokens_total{provider}`, `predictions_total{class_name}`.
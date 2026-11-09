from prometheus_client import Counter, Histogram

INFER = Histogram("inference_latency_seconds", "Image inference latency")
RAG = Histogram("rag_latency_seconds", "RAG retrieval latency")
LLM = Histogram("llm_latency_seconds", "LLM API latency", ["provider"])
LLM_ERR = Counter("llm_errors", "LLM API errors", ["provider"])          # -> llm_errors_total
LLM_TOK = Counter("llm_tokens", "LLM tokens used", ["provider"])         # -> llm_tokens_total
PRED = Counter("predictions", "Predictions by class", ["class_name"])    # -> predictions_total

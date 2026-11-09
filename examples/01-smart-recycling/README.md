# NANO AI Smart Recycling Assistant

An end-to-end AI app that **recognizes waste types from photos** and **answers recycling questions** from official documents (UNEP, EPA). All AI components run **locally and for free**.

| Component | Technology |
|---|---|
| Image classification (local AI) | PyTorch: SmallCNN vs MobileNetV2, best chosen by validation F1 |
| Chatbot (RAG) | MiniLM embeddings + ChromaDB + local LLM via Ollama (`qwen2.5:3b`) |
| Backend | Flask REST API + JWT + MySQL (raw SQL) |
| Frontend | Flutter (4 simple screens) |
| Deployment | Docker Compose |
| Monitoring | Prometheus + Grafana |

Paid LLMs (OpenAI, Claude, Gemini) remain available as alternatives via `.env`.

## Table of Contents
1. [How it Works](#1-how-it-works)
2. [Prerequisites](#2-prerequisites)
3. [Folder Structure](#3-folder-structure)
4. [Installation from Scratch](#4-installation-from-scratch)
5. [Daily Usage](#5-daily-usage)
6. [API Reference](#6-api-reference)
7. [Configuration](#7-configuration)
8. [Monitoring](#8-monitoring)
9. [Testing](#9-testing)
10. [Maintenance](#10-maintenance)
11. [Troubleshooting](#11-troubleshooting)
12. [Limitations and Future Work](#12-limitations-and-future-work)

---

## 1. How it Works

```text
Flutter ──HTTP + JWT──> Flask (backend/run.py)
                          ├─ classifier.py ─ PyTorch (model.pth)   -> class + confidence
                          ├─ rag.py ──────── ChromaDB + MiniLM      -> relevant document chunks
                          ├─ llm.py ──────── Ollama (local)         -> answer grounded in context
                          ├─ db.py ───────── MySQL (users, predictions, conversations)
                          └─ /metrics ────── Prometheus ──> Grafana
```

- **Classification:** photo → validation → resize/normalize (identical to training) → model → softmax → `{class, confidence}` → saved to MySQL.
- **Chat:** question → embedding → ChromaDB returns the 4 nearest chunks → prompt (numbered context + question) → LLM answers citing `[1]`, `[2]` → answer + sources → saved to MySQL.

**Rules enforced by the code**
- One architecture/preprocessing definition (`ai_models/model_def.py`) is shared by training, evaluation, and backend, so they cannot drift apart.
- The test set is untouched during model selection: `train.py` picks by validation F1; `evaluate.py` measures the test set once.
- Fixed seed, and the split is saved in `splits.json`, so results are reproducible.

---

## 2. Prerequisites

| Requirement | Notes |
|---|---|
| OS | Windows 10/11 (Linux/Mac: use `cp` instead of `copy`) |
| Python | 3.10+ (Docker image uses 3.11) |
| GPU | NVIDIA (developed on RTX 3050 4 GB); optional, but training is much slower without it |
| PyTorch + torchvision | Pre-installed with CUDA |
| XAMPP | MySQL/MariaDB for local development |
| Docker Desktop | Step 10 |
| Flutter SDK | Step 9 |
| Ollama | https://ollama.com (local LLM) |
| Disk | ~10 GB (dataset, models, Docker images, Ollama model) |
| Internet | Only for first-time downloads: dataset, MobileNetV2 weights, MiniLM, documents, Ollama model |

Tip: use a virtual environment: `python -m venv .venv` then `.venv\Scripts\activate`.

---

## 3. Folder Structure

```text
nano-smart-recycling/
├── .env.example                 # config template -> copy to .env
├── docker-compose.yml           # mysql, backend, prometheus, grafana
├── ai_models/
│   ├── config.json              # seed, split, image size, batch, epochs, learning rates
│   ├── model_def.py             # architecture + preprocessing (shared)
│   ├── prepare_data.py          # 70/15/15 stratified split
│   ├── train.py                 # train + select best model
│   ├── evaluate.py              # test-set evaluation + confusion matrix
│   ├── datasets/raw/            # TrashNet images (one folder per class)
│   ├── artifacts/waste_classifier/   # model.pth, class_names.json, config.json, curves, confusion matrix
│   └── notebooks/waste_classification.ipynb
├── rag/
│   ├── download_docs.py         # download UNEP + EPA docs
│   ├── ingest.py                # extract -> chunk -> embed -> ChromaDB
│   ├── documents/raw/           # source documents
│   └── vector_db/               # ChromaDB storage
├── backend/
│   ├── run.py                   # Flask app + all endpoints
│   ├── auth.py db.py classifier.py rag.py llm.py metrics.py
│   ├── init.sql                 # MySQL schema
│   ├── Dockerfile
│   └── tests/test_api.py
├── frontend/flutter_app/
├── monitoring/                  # prometheus.yml + Grafana provisioning & dashboard
├── scripts/download_dataset.py
└── docs/architecture.md
```

---

## 4. Installation from Scratch

Run commands from the project root unless stated. Each step has a **Success check**; don't continue until it passes.

### Step 0: Configuration and local LLM
**Goal:** prepare settings and the local language model.

```text
copy .env.example .env
```
In `.env` make sure: `LLM_PROVIDER=ollama`, `JWT_SECRET` is a random string (32+ chars), and `DB_PASSWORD` matches your XAMPP MySQL (default: empty).

Install Ollama, then:
```text
ollama pull qwen2.5:3b
ollama run qwen2.5:3b "Say hi"
```
**Success check:** the model replies (type `/bye` to exit).

### Step 1: Dataset
**Goal:** prepare TrashNet (cardboard, glass, metal, paper, plastic, trash) and split it into train/val/test.

```text
pip install -r ai_models/requirements.txt
python scripts/download_dataset.py
python ai_models/prepare_data.py
```
Without Kaggle credentials, download manually from https://www.kaggle.com/datasets/feyzazkefe/trashnet and extract into `ai_models/datasets/raw/` (any structure, as long as images sit in folders named after their class).

**Success check:** a table of image counts per class for train/val/test is printed. `trash` has the fewest images; this is normal.

### Step 2: Training
**Goal:** train SmallCNN and MobileNetV2 (transfer learning) and keep the best by validation F1.

```text
python ai_models/train.py
```
MobileNetV2 weights download on first run. If the GPU runs out of memory, the batch size halves automatically.

**Success check:** per-epoch logs, a final line naming the best model, and `ai_models/artifacts/waste_classifier/` containing `model.pth`, `class_names.json`, `config.json`, `history.json`, `curves.png`.

### Step 3: Evaluation
**Goal:** measure performance on the unseen test set.

```text
python ai_models/evaluate.py
```
**Success check:** per-class precision/recall/F1 and `confusion_matrix.png`. Typical confusions: glass/plastic, paper/cardboard.

### Step 4: Notebook demo (optional, for presentations)
**Goal:** explain the math (convolution, softmax + cross-entropy, Adam, metrics, cosine similarity).

```text
jupyter lab ai_models/notebooks/waste_classification.ipynb
```
Model cells need Step 2; RAG cells need Step 6.

### Step 5: Model serving
**Goal:** serve the model over REST. Code: `backend/classifier.py` (`predict()`) and `backend/run.py` (`/api/predict-image`, `/health`). Tested in Step 8, because endpoints require login.

### Step 6: RAG knowledge base
**Goal:** build a semantically searchable knowledge base.

```text
pip install -r rag/requirements.txt
python rag/download_docs.py
python rag/ingest.py
```
- `download_docs.py` fetches EPA pages and the UNEP PDF into `rag/documents/raw/`; failures are skipped. The UNEP PDF often fails automatically, so download it manually: https://wedocs.unep.org/items/35525547-da55-4563-bba8-df00a4e43ec2
- `ingest.py` chunks documents (~180 words, 40 overlap), embeds with MiniLM, and stores them in `rag/vector_db/`. Re-run whenever documents change.

Test retrieval, then the local LLM (Ollama must be running):
```text
cd backend
python -c "import rag; print(rag.retrieve('plastic bottle')[0])"
python -c "from dotenv import load_dotenv; load_dotenv('../.env'); import llm; print(llm.ask('Be brief','Say hi'))"
cd ..
```
**Success check:** `ingest.py` prints the total chunk count, retrieval returns relevant text with a source filename, and the LLM returns an answer plus a token count.

### Step 7: Chatbot (RAG + LLM)
**Goal:** combine retrieval and LLM into sourced answers. Code: `/api/chat` in `backend/run.py`. Tested in Step 8.

### Step 8: Database, auth, and API tests
**Goal:** store users/history and test every endpoint.

1. Start MySQL in XAMPP.
2. Create the schema: phpMyAdmin → Import → `backend/init.sql` (or `mysql -u root < backend/init.sql`).
3. Install dependencies and run:
```text
pip install -r backend/requirements.txt
python backend/run.py
```
4. In a new terminal (`cmd`; in PowerShell use `curl.exe`):
```text
curl localhost:5000/health
curl -X POST localhost:5000/api/register -H "Content-Type: application/json" -d "{\"username\":\"budi\",\"password\":\"secret123\"}"
curl -X POST localhost:5000/api/login -H "Content-Type: application/json" -d "{\"username\":\"budi\",\"password\":\"secret123\"}"
```
Copy the `token`, then:
```text
curl -X POST localhost:5000/api/predict-image -H "Authorization: Bearer TOKEN" -F "image=@bottle.jpg"
curl -X POST localhost:5000/api/chat -H "Authorization: Bearer TOKEN" -H "Content-Type: application/json" -d "{\"question\":\"How should I recycle a plastic bottle?\"}"
curl -H "Authorization: Bearer TOKEN" localhost:5000/api/history
curl -H "Authorization: Bearer TOKEN" localhost:5000/api/stats
```
**Success check:** `/health` returns `"status":"ok"`; prediction returns class + confidence; chat returns `answer` + `sources`; stats grow with each request. The first chat can take 10–30 s while Ollama loads the model.

### Step 9: Flutter
**Goal:** UI for login, classification, chat, and history.

```text
cd frontend/flutter_app
flutter create .
flutter pub get
```
After `flutter create .`:
1. Delete `test/widget_test.dart`.
2. In `android/app/src/main/AndroidManifest.xml`, add above `<application>`:
   ```xml
   <uses-permission android:name="android.permission.INTERNET"/>
   <uses-permission android:name="android.permission.CAMERA"/>
   ```
   and add `android:usesCleartextTraffic="true"` to the `<application>` tag.
3. Set `baseUrl` in `lib/api.dart`:
   - Android emulator: `http://10.0.2.2:5000` (default)
   - Physical device: `http://YOUR-LAPTOP-IP:5000` (same Wi-Fi; allow port 5000 in the firewall)
   - Chrome (web): `http://localhost:5000`

Run:
```text
flutter run                                   # emulator / physical device
flutter run -d web-server --web-port=8080     # recommended if the emulator is heavy; open http://localhost:8080
```
**Web mode requirements:**
- **CORS in the backend:** `pip install flask-cors`, add `flask-cors` to `backend/requirements.txt`, and in `backend/run.py` add `from flask_cors import CORS` and `CORS(app)` right after `app = Flask(__name__)`.
- **Web-safe upload:** `dart:io` `File` doesn't work on web, so send bytes (`XFile.readAsBytes()` + `http.MultipartFile.fromBytes`) and display with `Image.memory`.

**Success check:** register + login, a waste photo shows class and percentage, chat shows answers with sources, History populates. The backend must be running.

### Step 10: Docker and monitoring
**Goal:** run everything with one command and monitor it.

Prerequisites: Steps 2 and 6 done, Ollama running, `python backend/run.py` stopped (port 5000 must be free), and `flask-cors` in `backend/requirements.txt` if you use web mode.

```text
docker compose up --build -d
```
| Service | Address |
|---|---|
| Backend | http://localhost:5000 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (admin / admin), dashboard "NANO Smart Recycling" |
| MySQL (from host) | localhost:3307 |

The Docker database is separate from XAMPP, so register new users. Send a few requests (Step 8) to populate the graphs.

**Success check:** `localhost:5000/health` returns ok, Prometheus → Status → Targets shows `flask` as UP, and Grafana panels show data.

| MySQL connection | Address |
|---|---|
| XAMPP (development) | localhost:3306 |
| Docker, from host | localhost:3307 |
| Backend container → MySQL container | mysql:3306 |

---

## 5. Daily Usage

**Local development:** start MySQL in XAMPP → make sure Ollama is running → `python backend/run.py` → `flutter run` (or `flutter run -d web-server --web-port=8080`).

**Docker:** make sure Ollama is running → `docker compose up -d`. Stop with `docker compose down` (MySQL and Grafana data persist in volumes; add `-v` only to delete everything).

---

## 6. API Reference

All endpoints except register, login, health, and metrics need the header `Authorization: Bearer <token>`.

| Method | Path | Body | Success response |
|---|---|---|---|
| POST | `/api/register` | JSON `{username, password}` (password ≥ 6 chars) | 201 `{"message":"ok"}` |
| POST | `/api/login` | JSON `{username, password}` | 200 `{"token":"..."}` |
| POST | `/api/predict-image` | multipart, field `image` (max 5 MB) | `{"class":"plastic","confidence":0.94}` |
| POST | `/api/chat` | JSON `{question}` | `{"answer":"...","sources":[{"id":1,"source":"epa_how_to_recycle.html","snippet":"..."}]}` |
| GET | `/api/history` | – | `{predictions:[...], conversations:[...]}` (latest 50) |
| GET | `/api/stats` | – | `{total_predictions, total_chats, by_class:[{class,count,avg_confidence}]}` |
| GET | `/health` | – | `{status, db, model, model_version, llm_provider, llm_model}` |
| GET | `/metrics` | – | Prometheus format |

**Errors:** `400` invalid input, `401` not logged in / invalid or expired token, `409` username taken, `413` file over 5 MB, `502` LLM unreachable.

Users with role `admin` see stats for all users: `UPDATE users SET role='admin' WHERE username='budi';`

---

## 7. Configuration

**`.env`**

| Variable | Purpose | Example |
|---|---|---|
| `LLM_PROVIDER` | `ollama` (default, free), `openai`, `anthropic`, `gemini` | `ollama` |
| `LLM_MODEL` | Overrides the provider's default model | `qwen2.5:1.5b` |
| `OLLAMA_URL` | Ollama address (auto-routed to the host in Docker) | `http://localhost:11434` |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` | Paid providers only | |
| `JWT_SECRET` | Token signing key | random 32+ chars |
| `DB_HOST` `DB_PORT` `DB_USER` `DB_PASSWORD` `DB_NAME` | Local MySQL | `localhost`, `3306`, `root`, empty, `nano_recycling` |
| `DOCKER_DB_PASSWORD` | Docker MySQL root password | `root` |

**`ai_models/config.json`:** `seed`, `split`, `image_size` (224), `mean`/`std` (ImageNet), `batch_size` (32), `epochs` (10), `num_workers`, per-model learning rate. Re-run Steps 1–3 after changing it.

**Changing the local LLM:** `ollama pull <model>`, set `LLM_MODEL=<model>`, restart the backend.

---

## 8. Monitoring

Grafana → dashboard **NANO Smart Recycling**:

| Panel | Metric | Meaning |
|---|---|---|
| Request rate | `flask_http_request_total` | Traffic per HTTP status |
| API p95 latency | `flask_http_request_duration_seconds` | 95% of requests are faster than this |
| HTTP 5xx | `flask_http_request_total{status=~"5.."}` | Server failures |
| Image inference p95 | `inference_latency_seconds` | Model prediction time |
| RAG retrieval p95 | `rag_latency_seconds` | Document retrieval time |
| LLM latency p95 | `llm_latency_seconds{provider}` | LLM response time |
| LLM errors | `llm_errors_total{provider}` | Failed LLM calls |
| LLM tokens | `llm_tokens_total{provider}` | Token usage |
| Predictions per class | `predictions_total{class_name}` | Classification distribution |

**Phase 2 (optional):** host/container/database monitoring. Add Node Exporter, cAdvisor, and MySQL Exporter services to `docker-compose.yml` **first**, then uncomment their jobs in `monitoring/prometheus.yml`. Create alerts from Grafana's Alerting menu. Node Exporter and cAdvisor target Linux and are less accurate on Docker Desktop for Windows.

---

## 9. Testing

```text
cd backend
pytest -q
```
Covers: failed login, protected endpoints, prediction format, non-image rejection, RAG retrieval, chat validation, `/health` and `/metrics`. Requires MySQL running with the schema imported, a trained model, and a populated `rag/vector_db`.

If you hit `NodeId object has no attribute '_str_cache'`, your pytest version is unstable: `pip install "pytest<9.2" --force-reinstall`.

---

## 10. Maintenance

**Retraining:**
1. Add/change data, then `python ai_models/prepare_data.py`
2. `python ai_models/train.py` (writes a new `version` in `artifacts/waste_classifier/config.json`)
3. `python ai_models/evaluate.py` and compare F1 with the previous version
4. Restart the backend (`docker compose restart backend` in Docker)
5. Confirm `/health` shows the new `model_version`

Keep a copy of the old `artifacts/waste_classifier/` folder to allow rollback.

**Updating the RAG knowledge base:** put new PDF/HTML/TXT files in `rag/documents/raw/`, run `python rag/ingest.py`, restart the backend (the collection loads at startup).

**Backup:** MySQL (`mysqldump`), `ai_models/artifacts/`, `rag/vector_db/`.

---

## 11. Troubleshooting

| Symptom | Cause and solution |
|---|---|
| `prepare_data.py`: no images found | Images aren't in `datasets/raw/`, or parent folders aren't named after the classes |
| Kaggle download fails | No credentials: download manually into `datasets/raw/` |
| `CUDA out of memory` while training | Batch size auto-reduces; if it still fails, close other apps or lower `batch_size` |
| UNEP PDF download fails | Download manually into `rag/documents/raw/`, re-run `ingest.py` |
| `Collection [recycling] does not exist` | Run `python rag/ingest.py` first |
| Docker: collection unreadable / chromadb version error | `chromadb` versions on host and in the container must match; install the container's version locally, then re-ingest |
| pytest `NodeId ... '_str_cache'` | `pip install "pytest<9.2" --force-reinstall` |
| Docker: backend keeps restarting | Check logs. If `ModuleNotFoundError: flask_cors`, add `flask-cors` to `backend/requirements.txt` and run `docker compose up -d --build backend` |
| `Unknown database 'nano_recycling'` | `init.sql` not imported |
| `Access denied for user 'root'` | Check `DB_PASSWORD` in `.env` |
| `cryptography` error on MySQL connection | `pip install cryptography` |
| `FileNotFoundError ... model.pth` | Training not done, or wrong `MODEL_DIR` |
| 401 although logged in | Token expired (default 15 min) or wrong `Authorization` header |
| 502 `LLM error: ConnectionError` | Ollama isn't running: `ollama serve` |
| 502 `LLM error: HTTPError` | Wrong or missing model: `ollama list`, `ollama pull <model>` |
| Chat very slow | Normal on the first call; try `qwen2.5:1.5b` and close GPU-heavy apps |
| Docker: backend can't reach Ollama | Set the environment variable `OLLAMA_HOST=0.0.0.0`, restart Ollama |
| Port already in use | 5000 (backend), 3306/3307 (MySQL), 9090, 3000, 11434: stop the conflicting process |
| Flutter can't connect | Check `baseUrl`, `INTERNET` permission, `usesCleartextTraffic`, and the firewall for physical devices; on web, also check CORS |
| Grafana empty / panels without data | Send requests, check Prometheus → Status → Targets (`flask` must be UP), and make sure the time range covers your requests |

---

## 12. Limitations and Future Work

**Limitations**
- Login tokens last 15 minutes by default (`flask-jwt-extended`), so users must log in again. To extend, add in `backend/run.py`: `app.config["JWT_ACCESS_TOKEN_EXPIRES"] = 86400` (1 day).
- A 3B model sometimes answers untidily. Answers are restricted to the document context and say "I don't know" when it lacks the answer.
- Documents are in English, and MiniLM is mainly English, so retrieval works best with English questions.
- The classifier only knows the 6 TrashNet categories and cannot say "unknown".
- In Docker, image inference runs on CPU.
- No rate limiting or HTTPS: don't expose the app to the internet without extra security.

**Future work:** object detection, Indonesian-language documents, multilingual embeddings, IoT (MQTT, Firebase, MongoDB), Grafana alerting, cloud deployment.

## Data Sources
- TrashNet (Kaggle: `feyzazkefe/trashnet`)
- UNEP: Waste Segregation at Source
- US EPA: Recycling Basics; How Do I Recycle Common Recyclables
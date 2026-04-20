# Clinical Architect AI — Architecture & Developer Reference

> **Purpose of this file:** Complete technical reference for the project. Any developer or AI assistant should be able to understand, run, debug, or extend the system using only this document.

---

## 1. Project Overview

**Clinical Architect AI** is a local, privacy-first clinical decision-support chatbot. It:

- Accepts a doctor–patient consultation as **typed text** or **recorded audio**
- Extracts structured clinical data (symptoms, duration, vitals, trigger) via **Phi-3** running locally through **Ollama**
- Predicts a **differential diagnosis** (top-3 ranked diseases) using dense semantic embeddings
- Generates a **clinical insight** paragraph via Phi-3
- Provides an **AI chat assistant** (RAG-style) backed by the full patient context
- Persists all **patients, consultations, and chat messages** in a local SQLite database
- Displays everything in a **Streamlit web UI** closely matching a professional clinical dashboard design

> ⚠️ **All inference is 100% local.** No data leaves the machine. No API keys required.

---

## 2. Tech Stack

| Layer | Technology | Version |
|---|---|---|
| **Language** | Python | 3.12.5 |
| **Frontend UI** | Streamlit | 1.56.0 |
| **Database ORM** | SQLAlchemy | 2.0.49 |
| **Database** | SQLite (file: `medical_records.db`) | built-in |
| **LLM Backend** | Ollama (local server) | 0.6.1 |
| **LLM Model** | Phi-3 (`phi3:latest`) | 2.2 GB |
| **Semantic Embeddings** | sentence-transformers (`all-MiniLM-L6-v2`) | 5.3.0 |
| **Speech-to-Text** | OpenAI Whisper (`base` model) | 20250625 |
| **Audio Decoder** | FFmpeg | 8.1 (Gyan build) |
| **Data** | Pandas | 2.2.3 |
| **Deep Learning runtime** | PyTorch | 2.11.0 |
| **Transformers** | Hugging Face Transformers | 5.5.0 |

> All legacy files (`app.py`, `src.py`, `test_input.py`, `temp_source.txt`) have been removed from the project.

---

## 3. File Structure

```
c:\Medical chatbot\
│
├── streamlit_app.py        ← MAIN ENTRYPOINT — full Streamlit UI
├── engine.py               ← ML inference engine (Whisper, Phi-3, embeddings)
├── db.py                   ← Database access layer (CRUD via SQLAlchemy)
├── models.py               ← SQLAlchemy ORM table definitions
│
├── comorbidities.csv       ← Disease knowledge base (symptoms → disease)
├── medical_records.db      ← SQLite database (auto-created on first run)
│
├── benchmark.py            ← Accuracy benchmarking module
├── benchmark_results.json  ← Cached KPIs from benchmark runs
├── conversations_with_disease/ ← Ground truth disease dataset (200 cases)
│
└── architecture.md         ← This file
```

---

## 4. How to Run

### Prerequisites (one-time setup)
```powershell
# 1. Install Python packages
pip install streamlit sqlalchemy openai-whisper ollama sentence-transformers pandas torch

# 2. Install FFmpeg (required for Whisper audio processing)
winget install --id Gyan.FFmpeg -e --silent
# Then RESTART your terminal so ffmpeg is on PATH

# 3. Pull the Phi-3 model into Ollama
ollama pull phi3
# Ollama must be running in the background before launching the app
# It starts automatically when you run any ollama command
```

### Run the App
```powershell
cd "c:\Medical chatbot"
python -m streamlit run streamlit_app.py
# Opens at: http://localhost:8501
```

> **Note:** Use `python -m streamlit` instead of just `streamlit` because the Scripts directory may not be on PATH. This always works.

---

## 5. Architecture — Data Flow

```
User Input (text or audio)
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│                  streamlit_app.py (UI)                  │
│  - Manages all Streamlit session_state                  │
│  - Renders 5-page dashboard (sidebar nav)               │
│  - Calls engine.py for ML, db.py for persistence        │
└──────────────┬──────────────────────┬───────────────────┘
               │                      │
               ▼                      ▼
     ┌─────────────────┐    ┌──────────────────────┐
     │   engine.py     │    │       db.py           │
     │  (ML Pipeline)  │    │  (Data Persistence)   │
     └────────┬────────┘    └──────────┬────────────┘
              │                        │
    ┌─────────┴──────────┐   ┌────────┴────────────┐
    │  Whisper (STT)     │   │  SQLite              │
    │  Phi-3 via Ollama  │   │  (medical_records.db)│
    │  all-MiniLM-L6-v2  │   │  via models.py ORM   │
    │  comorbidities.csv │   └─────────────────────┘
    └────────────────────┘
```

### Step-by-step pipeline:
1. **Input** → User types symptoms OR records audio in the "Diagnostics" tab
2. **Transcription** → `engine.transcribe_audio()` runs Whisper on the `.wav` file (skipped for typed text)
3. **Extraction** → `engine.extract_clinical_data()` sends transcript to Phi-3 with a strict JSON prompt
   - Phi-3 returns a JSON object inside possible freetext → **regex extracts** just the `{...}` block
   - If Phi-3 returns empty symptoms → **keyword fallback** scans transcript against 40+ known symptoms
4. **Prediction** → `engine.predict_diseases()` embeds the symptom list and cosine-similarity-ranks all rows in `comorbidities.csv`; returns top-3
5. **Insight** → `engine.generate_clinical_insight()` sends transcript + top diagnosis back to Phi-3 for a 2-sentence clinical summary
6. **Persist** → `db.save_consultation()` stores everything to SQLite
7. **Chat** → `engine.chat_with_context()` uses the consultation transcript + extracted JSON as the system prompt for RAG-style Phi-3 conversation; each message saved via `db.save_message()`. If no patient context is provided, it falls back to a "General Medical Assistant" mode.

---

## 6. Database Schema

**File:** `medical_records.db` (SQLite, auto-created at `c:\Medical chatbot\medical_records.db`)

### `patients`
| Column | Type | Notes |
|---|---|---|
| `id` | INTEGER PK | auto-increment |
| `reference_id` | VARCHAR(20) | e.g. `PT-8829`, unique |
| `name` | VARCHAR(100) | required |
| `age` | INTEGER | optional |
| `gender` | VARCHAR(20) | optional |
| `specialty` | VARCHAR(100) | default `"General"` |
| `created_at` | DATETIME | UTC, auto |

### `consultations`
| Column | Type | Notes |
|---|---|---|
| `id` | INTEGER PK | auto-increment |
| `patient_id` | INTEGER FK | → `patients.id` |
| `transcript` | TEXT | raw text / STT output |
| `extracted_json` | TEXT | JSON string of Phi-3 extraction |
| `predicted_diseases_json` | TEXT | JSON array `[{disease, score, similarity_pct}]` |
| `clinical_insight` | TEXT | Phi-3 generated paragraph |
| `timestamp` | DATETIME | UTC, auto |

### `chat_messages`
| Column | Type | Notes |
|---|---|---|
| `id` | INTEGER PK | auto-increment |
| `consultation_id` | INTEGER FK | → `consultations.id` |
| `role` | VARCHAR(20) | `"user"` or `"assistant"` |
| `content` | TEXT | message body |
| `timestamp` | DATETIME | UTC, auto |

---

## 7. Module Reference

### `streamlit_app.py` — UI entrypoint

**Session state keys** (managed with `st.session_state`):

| Key | Type | Description |
|---|---|---|
| `page` | str | Active page: `dashboard`, `history`, `diagnostics`, `lab`, `settings` |
| `patient_id` | int \| None | Currently selected patient DB id |
| `consultation_id` | int \| None | Current consultation DB id |
| `transcript` | str | Raw text of the current consultation |
| `extracted` | dict | Phi-3 clinical extraction result |
| `diseases` | list[dict] | Top-3 `{disease, score, similarity_pct}` |
| `insight` | str | Phi-3 clinical insight text |
| `analysis_done` | bool | Whether analysis has been run for current consultation |
| `chat` | list[dict] | In-memory chat: `[{"role": "user"/"assistant", "content": "..."}]` |

**Key internal functions:**
- `_load_models()` — `@st.cache_resource` wrapper; loads ML models once per server session
- `_run_analysis()` — runs the full ML pipeline on `st.session_state.transcript`, updates session state and DB
- `_handle_chat(user_msg)` — sends message to Phi-3, appends to session state, persists to DB
- `_render_transcript(text)` — renders DR:/PT: labelled transcript as coloured HTML
- `_similarity_bar(name, pct, score)` — renders a gradient progress bar for each disease prediction
- `_symptom_badges(symptoms)` — renders symptom list as blue pill badges

**Pages:**
| Page key | Description |
|---|---|
| `dashboard` | Stats overview (patient count, consultation count), recent patients quick-launch |
| `history` | Searchable list of all patients → expandable consultations → "Load" button to resume |
| `diagnostics` | Main clinical view: transcript input, structured extraction, differential diagnosis, AI chat |
| `lab` | Placeholder (future integration) |
| `settings` | Model selector dropdowns, DB path display, reset button |

---

### `engine.py` — ML Inference Engine

**Singleton model store:** `_M: dict` — populated once by `init_models()`, reused on every call.

| Function | Signature | Description |
|---|---|---|
| `init_models()` | `→ dict` | Loads Whisper base, `all-MiniLM-L6-v2`, comorbidities embeddings. Call once. |
| `transcribe_audio(path)` | `→ (str, str\|None)` | Returns `(transcript, error)`. Error is None on success. |
| `extract_clinical_data(transcript)` | `→ dict` | Phi-3 JSON extraction + regex parse + keyword fallback |
| `predict_diseases(symptoms, top_k=3)` | `→ list[dict]` | Cosine similarity ranking against comorbidities DB |
| `generate_clinical_insight(transcript, extracted, top_disease)` | `→ str` | Phi-3 2-sentence clinical summary |
| `chat_with_context(history, transcript, extracted, user_message)` | `→ str` | RAG Phi-3 chat; history is last 8 messages |

**Phi-3 robustness strategy:**
1. Send strict JSON-only prompt
2. Use `re.search(r'\{.*\}', raw, re.DOTALL)` to extract JSON even when Phi-3 adds surrounding text
3. If `json.loads()` fails → fall back to keyword scan against `KNOWN_SYMPTOMS` list (40+ terms)
4. Result always has `symptoms` key populated

---

### `db.py` — Database Access Layer

Uses SQLAlchemy with a single SQLite engine. All functions open and close their own session (no session leaks).

| Function | Description |
|---|---|
| `init_db()` | Creates all tables via `Base.metadata.create_all()`. Safe to call multiple times. |
| `create_patient(name, age, gender, specialty)` | Inserts patient, returns `(id, reference_id)` |
| `get_all_patients()` | Returns list of `Patient` ORM objects, newest first |
| `get_patient(patient_id)` | Returns single `Patient` ORM object or `None` |
| `save_consultation(...)` | Inserts consultation, returns new `consultation.id` |
| `update_consultation(consultation_id, ...)` | Updates existing consultation in place |
| `get_consultations_for_patient(patient_id)` | Returns list of dicts (detached from session) |
| `get_consultation(consultation_id)` | Returns single dict or `None` |
| `save_message(consultation_id, role, content)` | Appends one chat message |
| `get_messages(consultation_id)` | Returns list of `{role, content, ts}` dicts |
| `delete_patient(patient_id)` | Deletes a patient, cascading deletion to all consultations/messages |

**DB path:** `c:\Medical chatbot\medical_records.db` — set as `_DB_PATH` constant in `db.py`.

---

### `models.py` — ORM Definitions

Defines `Base`, `Patient`, `Consultation`, `ChatMessage` using SQLAlchemy declarative base.
`_gen_ref()` generates unique `PT-XXXX` reference IDs (4 random digits).

---

### `benchmark.py` — Accuracy Benchmarking

Evaluates the symptom extraction and disease prediction pipeline against ground truth data.

| Function | Description |
|---|---|
| `seed_and_benchmark(...)` | Seeds 200 conversations into SQLite, evaluates, caches results |
| `run_benchmark(...)` | Evaluates conversations locally without DB persistence |
| `get_cached_results()` | Loads cached JSON metrics for instant dashboard display |

---

### `comorbidities.csv` — Knowledge Base

**Format:** CSV with columns `disease`, `symptoms`, `typical_age_group`, `related_comorbidities`

The engine creates a combined column at load time:
```python
df["Symptoms_and_Comorbidities"] = df["symptoms"] + " " + df["related_comorbidities"]
```
This column is then embedded with `all-MiniLM-L6-v2` and cached for cosine similarity search.

Currently contains **20 prostate/urological conditions**. To add new diseases: append rows to `comorbidities.csv` and restart the app (embeddings are re-computed on startup).

---

## 8. Known Issues & Fixes Applied

| Issue | Root Cause | Fix |
|---|---|---|
| `KeyError: 'Symptoms_and_Comorbidities'` | CSV has `symptoms` + `related_comorbidities` columns, not a pre-combined one | `engine.py` creates the combined column at runtime |
| `KeyError: 'Disease'` | CSV column is lowercase `disease` | Fixed to `df["disease"]` |
| `"Insufficient symptom data"` when typing | Phi-3 wraps JSON in markdown fences (` ```json ``` `), breaking `json.loads` | Regex extracts `{...}` block + keyword fallback |
| `WinError 2` on audio recording | `ffmpeg` not installed; Whisper requires it to decode audio | Installed via `winget install Gyan.FFmpeg`; requires terminal restart |
| Gradio passed empty audio path on text input | Gradio checked audio before text input | Reordered to check `text_input` first in `app.py` (now legacy) |
| Streamlit `_handle_chat` not defined | Function was at file bottom, called in page block | Moved to helpers section above page router |

---

## 9. Design Decisions

### Why local-only?
Patient data is PHI (Protected Health Information). Running everything locally (Ollama + SQLite) means zero data transmission and no cloud dependencies.

### Why Phi-3 for extraction over regex?
A pure-regex extractor misses context (e.g. "it gets worse when I walk" → trigger = "physical exertion"). Phi-3 understands clinical language. The keyword fallback is a safety net, not the primary path.

### Why `all-MiniLM-L6-v2` for disease matching?
It's fast (22M params), runs well on CPU, and produces good semantic similarity for short medical-symptom texts. The cosine similarity approach is more robust than exact keyword matching.

### Why Streamlit over Gradio?
Gradio is good for quick demos but lacks multi-page routing, proper state management, and database integration. Streamlit's `session_state` and layout primitives allow a full clinical-dashboard grade UI.

### Why SQLite over PostgreSQL?
This is a single-user local deployment. SQLite requires zero server setup, and SQLAlchemy makes migrating to PostgreSQL trivial later (just change `DATABASE_URL`).

---

## 10. Extending the System

### Add a new disease to the knowledge base
Append a row to `comorbidities.csv`:
```csv
New Disease Name,"symptom1; symptom2; symptom3",Age group,"comorbidity1; comorbidity2"
```
Restart the app — embeddings are recomputed automatically.

### Switch to a different LLM
In `engine.py`, change all `model="phi3"` references to any model available in Ollama:
```python
ollama pull llama3        # then use model="llama3"
ollama pull mistral       # then use model="mistral"
```

### Switch to a cloud database
In `db.py`, change `DATABASE_URL`:
```python
DATABASE_URL = "postgresql://user:password@localhost/clinical_db"
pip install psycopg2-binary
```
No other changes needed.

### Add authentication
Wrap `streamlit_app.py` with `streamlit-authenticator`:
```powershell
pip install streamlit-authenticator
```

### Enable GPU inference for Whisper
```python
# In engine.py, init_models():
_M["whisper"] = whisper.load_model("base", device="cuda")
```

---

## 11. Environment Summary

```
OS:            Windows 10/11
Shell:         PowerShell
Python:        3.12.5
               Location: C:\Program Files\Python312\python.exe
               User packages: C:\Users\chandrupol\AppData\Roaming\Python\Python312\

FFmpeg:        8.1 (Gyan.dev full build)
               Installed via: winget install Gyan.FFmpeg
               Command aliases: ffmpeg, ffplay, ffprobe

Ollama:        0.6.1  (runs as background service)
               Models: phi3:latest (2.2 GB)
               API: http://localhost:11434

Streamlit:     1.56.0
               Run: python -m streamlit run streamlit_app.py
               URL: http://localhost:8501

Database:      SQLite
               File: c:\Medical chatbot\medical_records.db
               ORM: SQLAlchemy 2.0.49
```

---

## 12. Quick Command Reference

```powershell
# Start the app
cd "c:\Medical chatbot"
python -m streamlit run streamlit_app.py

# Check Ollama models
ollama list

# Pull a new model
ollama pull phi3

# Verify ffmpeg is installed
ffmpeg -version

# Inspect the database directly
python -c "import db; db.init_db(); ps=db.get_all_patients(); print([(p.name,p.reference_id) for p in ps])"

# Check Python package versions
pip show streamlit sqlalchemy openai-whisper ollama sentence-transformers

# Reset / delete the database and start fresh
del medical_records.db
```

---

*Last updated: 2026-04-06 | Author: Clinical Architect AI dev session*

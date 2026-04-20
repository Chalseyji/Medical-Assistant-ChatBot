"""
engine.py – ML inference engine for the Medical Chatbot.
All heavy models are loaded once via a module-level singleton dict.
Call init_models() before any inference function.
"""
import os
import re
import json
import logging

import ollama
import pandas as pd
from sentence_transformers import SentenceTransformer, util

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Singleton model store
# ---------------------------------------------------------------------------
_M: dict = {}

KNOWN_SYMPTOMS = [
    "fever", "chills", "cough", "nausea", "vomiting", "fatigue",
    "chest pain", "chest tightness", "pelvic pain", "back pain",
    "headache", "dizziness", "shortness of breath", "dyspnea",
    "diarrhea", "constipation", "weight loss", "frequent urination",
    "nocturia", "urgency", "hematuria", "dysuria", "recurrent infections",
    "recurrent utis", "pelvic discomfort", "erectile dysfunction",
    "perineal pain", "burning", "inflammation", "swelling", "rash",
    "itching", "discharge", "blood in urine", "weak urine stream",
    "straining to urinate", "incomplete emptying", "painful ejaculation",
    "low back pain", "malaise", "bone pain", "hypertension",
    "palpitations", "syncope", "edema", "orthopnea", "pain",
]


def init_models() -> dict:
    """Load all heavy models exactly once and cache them."""
    if "embedder" not in _M:
        logger.info("Loading SentenceTransformer …")
        _M["embedder"] = SentenceTransformer("all-MiniLM-L6-v2")

    if "df" not in _M:
        logger.info("Loading comorbidities database …")
        csv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "comorbidities.csv")
        df = pd.read_csv(csv_path)
        df["Symptoms_and_Comorbidities"] = (
            df["symptoms"].astype(str) + " " +
            df["related_comorbidities"].fillna("").astype(str)
        )
        _M["df"] = df
        _M["db_embs"] = _M["embedder"].encode(
            df["Symptoms_and_Comorbidities"].tolist(), convert_to_tensor=True
        )

    if "whisper" not in _M:
        try:
            import whisper
            logger.info("Loading Whisper base model …")
            _M["whisper"] = whisper.load_model("base")
        except Exception as e:
            logger.warning(f"Whisper load failed: {e}")
            _M["whisper"] = None

    return _M


# ---------------------------------------------------------------------------
# Transcription
# ---------------------------------------------------------------------------

def transcribe_audio(audio_path: str) -> tuple[str, str | None]:
    """
    Returns (transcript_text, error_message).
    error_message is None on success.
    """
    m = init_models()
    if m.get("whisper") is None:
        return "", "Whisper model is not available (check ffmpeg installation)."
    try:
        result = m["whisper"].transcribe(audio_path)
        return result["text"].strip(), None
    except Exception as e:
        return "", f"Transcription error: {str(e)}"


# ---------------------------------------------------------------------------
# Clinical data extraction (Phi-3 + keyword fallback)
# ---------------------------------------------------------------------------

def extract_clinical_data(transcript: str) -> dict:
    prompt = f"""You are a clinical data extractor. Analyze this transcript carefully.

Transcript: "{transcript}"

Respond ONLY with a valid JSON object. No explanation, no markdown fences, just the JSON:
{{
  "entity": "patient name if mentioned, else null",
  "chief_complaint": "main presenting complaint in a short phrase",
  "symptoms": ["symptom1", "symptom2"],
  "duration": "how long symptoms have been present",
  "vitals": {{"systolic": null, "diastolic": null, "heart_rate": null}},
  "trigger": "what worsens symptoms if mentioned",
  "medications": [],
  "history_present_illness": {{"onset": "", "exacerbation": "", "associated_symptoms": []}}
}}"""

    extracted: dict = {}
    try:
        resp = ollama.chat(
            model="phi3",
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.0},
        )
        raw = resp["message"]["content"]
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        if m:
            extracted = json.loads(m.group(0).strip())
    except Exception as e:
        logger.warning(f"Phi-3 extraction failed: {e}")

    # Keyword fallback – always ensure we have something
    if not extracted.get("symptoms"):
        found = [s for s in KNOWN_SYMPTOMS if s.lower() in transcript.lower()]
        extracted["symptoms"] = found
        extracted["_source"] = "keyword_fallback"

    return extracted


# ---------------------------------------------------------------------------
# Disease prediction
# ---------------------------------------------------------------------------

def predict_diseases(symptoms: list[str], top_k: int = 3) -> list[dict]:
    """Return top-k diseases with similarity scores."""
    m = init_models()
    if not symptoms:
        return []

    symptoms_str = ", ".join(symptoms)
    embedder = m["embedder"]
    db_embs = m["db_embs"]
    df = m["df"]

    patient_emb = embedder.encode(symptoms_str, convert_to_tensor=True)
    raw_scores = util.cos_sim(patient_emb, db_embs)[0].tolist()

    indexed = sorted(enumerate(raw_scores), key=lambda x: x[1], reverse=True)
    results = []
    for idx, score in indexed[:top_k]:
        results.append({
            "disease": df.iloc[idx]["disease"],
            "score": round(float(score), 4),
            "similarity_pct": round(float(score) * 100, 1),
        })
    return results


# ---------------------------------------------------------------------------
# Clinical insight generation
# ---------------------------------------------------------------------------

def generate_clinical_insight(transcript: str, extracted: dict, top_disease: str) -> str:
    symptoms = extracted.get("symptoms", [])
    prompt = f"""You are a clinical decision support AI.

Patient transcript (excerpt): "{transcript[:600]}"
Top predicted diagnosis: {top_disease}
Reported symptoms: {", ".join(symptoms)}

Write exactly 2 concise clinical sentences: one summarising the key finding and one suggesting an immediate clinical action or investigation. Be medically precise."""

    try:
        resp = ollama.chat(
            model="phi3",
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.3},
        )
        return resp["message"]["content"].strip()
    except Exception as e:
        return f"Clinical insight unavailable ({e})."


# ---------------------------------------------------------------------------
# RAG chatbot
# ---------------------------------------------------------------------------

def chat_with_context(
    history: list[dict],
    transcript: str,
    extracted: dict,
    user_message: str,
) -> str:
    """
    history: list of {"role": "user"|"assistant", "content": "..."}
    Returns assistant reply string.
    """
    if transcript or extracted:
        system = f"""You are an AI Clinical Intelligence Assistant.

Patient Transcript: "{transcript[:800]}"
Extracted Clinical Data:
{json.dumps(extracted, indent=2)[:600]}

Answer questions about this specific patient accurately and concisely.
If information is not present in the transcript, say so clearly.
Never fabricate clinical data."""
    else:
        system = "You are a helpful AI Medical Assistant. You can answer general medical queries, engage in normal conversation, and assist the user as needed."

    messages = [{"role": "system", "content": system}]
    for msg in history[-8:]:          # last 8 for context window
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": user_message})

    try:
        resp = ollama.chat(
            model="phi3",
            messages=messages,
            options={"temperature": 0.3},
        )
        return resp["message"]["content"].strip()
    except Exception as e:
        return f"⚠ Error communicating with Phi-3: {e}"

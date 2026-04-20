"""
benchmark.py – Seed conversations into DB & accuracy benchmarking.

1. seed_and_benchmark() reads all 200 conversations from conversations_with_disease/,
   creates a patient + consultation for each in the database (running the full
   extraction → prediction pipeline), then compares predictions to the known
   diagnosis and computes accuracy KPIs.

2. run_benchmark() does a lightweight (no DB) pass for quick testing.

Results are cached to benchmark_results.json so the dashboard displays KPIs instantly.
"""

import os
import json
import logging
import re
from datetime import datetime

logger = logging.getLogger(__name__)

_ROOT = os.path.dirname(os.path.abspath(__file__))
_DISEASE_DIR = os.path.join(_ROOT, "conversations_with_disease")
_RESULTS_FILE = os.path.join(_ROOT, "benchmark_results.json")

# ── Fuzzy disease name mapping ──────────────────────────────────────────────
_DISEASE_ALIASES = {
    "benign prostatic hyperplasia": [
        "benign prostatic hyperplasia",
    ],
    "prostate cancer": [
        "prostate cancer",
    ],
    "acute prostatitis": [
        "acute bacterial prostatitis",
    ],
    "chronic prostatitis": [
        "chronic bacterial prostatitis",
    ],
    "chronic pelvic pain syndrome": [
        "chronic pelvic pain syndrome",
    ],
    "asymptomatic inflammatory prostatitis": [
        "asymptomatic inflammatory prostatitis",
    ],
    "tuberculous prostatitis": [
        "tuberculous prostatitis",
    ],
}


def _normalize(name: str) -> str:
    """Lowercase, strip, remove extra spaces."""
    return re.sub(r"\s+", " ", name.strip().lower())


def _disease_matches(predicted: str, ground_truth: str) -> bool:
    """Check if a predicted disease name matches the ground truth, with fuzzy logic."""
    pred = _normalize(predicted)
    gt = _normalize(ground_truth)

    # Exact or substring match
    if pred == gt or gt in pred or pred in gt:
        return True

    # Check alias table
    aliases = _DISEASE_ALIASES.get(gt, [])
    for alias in aliases:
        if alias in pred or pred in alias:
            return True

    return False


def _parse_ground_truth_file(filepath: str) -> tuple:
    """Read a conversation_with_disease file. Returns (conversation_text, diagnosis)."""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    parts = content.rsplit("Diagnosis:", 1)
    if len(parts) == 2:
        conversation = parts[0].strip()
        diagnosis = parts[1].strip()
    else:
        conversation = content.strip()
        diagnosis = None

    return conversation, diagnosis


def _extract_patient_name(conversation: str, file_index: int) -> str:
    """Try to extract a patient name from conversation, else generate one."""
    return f"Seed Patient #{file_index}"


def _extract_age_group(conversation: str) -> int:
    """Parse age from conversation text."""
    text_lower = conversation.lower()
    if ">60" in text_lower or "older" in text_lower:
        return 65
    elif ">50" in text_lower or "60-80" in text_lower:
        return 55
    elif "30-60" in text_lower or "middle-aged" in text_lower or "30-50" in text_lower:
        return 45
    elif "25-55" in text_lower or "adults" in text_lower:
        return 40
    elif "20-50" in text_lower or "younger" in text_lower:
        return 35
    return 50


# ===========================================================================
# SEED & BENCHMARK  (full DB seeding + accuracy calculation)
# ===========================================================================

def seed_and_benchmark(use_phi3: bool = False, progress_callback=None) -> dict:
    """
    Seed all 200 conversations into the database as patient records,
    run the full extraction + prediction pipeline on each, then
    compute accuracy by comparing predictions to the ground truth.

    Args:
        use_phi3: If True, use Phi-3 for symptom extraction (slow).
                  If False, use keyword fallback (fast).
        progress_callback: Optional callable(current, total, message).

    Returns:
        dict with accuracy KPIs and per-case details.
    """
    import engine
    import db

    engine.init_models()

    files = sorted(
        [f for f in os.listdir(_DISEASE_DIR) if f.endswith(".txt")],
        key=lambda x: int(re.search(r"(\d+)", x).group(1)) if re.search(r"(\d+)", x) else 0,
    )

    total = len(files)
    correct_top1 = 0
    correct_top3 = 0
    details = []
    seeded_patients = 0

    for idx, fname in enumerate(files):
        filepath = os.path.join(_DISEASE_DIR, fname)
        conversation, ground_truth = _parse_ground_truth_file(filepath)

        if not ground_truth:
            logger.warning(f"No diagnosis found in {fname}, skipping.")
            continue

        file_num = int(re.search(r"(\d+)", fname).group(1)) if re.search(r"(\d+)", fname) else idx + 1

        # ── Step 1: Create patient in DB ──
        patient_name = f"Seed Patient #{file_num}"
        age = _extract_age_group(conversation)
        specialty = ground_truth  # use the ground truth disease as specialty tag
        pid, pref = db.create_patient(patient_name, age, "Male", specialty)
        seeded_patients += 1

        # ── Step 2: Extract symptoms ──
        if use_phi3:
            extracted = engine.extract_clinical_data(conversation)
        else:
            found = [s for s in engine.KNOWN_SYMPTOMS if s.lower() in conversation.lower()]
            extracted = {"symptoms": found, "_source": "keyword_seeded"}

        symptoms = extracted.get("symptoms", [])

        # ── Step 3: Predict diseases ──
        predictions = engine.predict_diseases(symptoms, top_k=3)

        # ── Step 4: Generate clinical insight ──
        top_dx = predictions[0]["disease"] if predictions else "Unknown"
        if use_phi3:
            insight = engine.generate_clinical_insight(conversation, extracted, top_dx)
        else:
            insight = f"Seed data — Ground truth: {ground_truth}. Predicted: {top_dx}."

        # ── Step 5: Save consultation to DB ──
        cid = db.save_consultation(pid, conversation, extracted, predictions, insight)

        # ── Step 6: Compare predictions vs ground truth ──
        top1_match = False
        top3_match = False

        if predictions:
            top1_match = _disease_matches(predictions[0]["disease"], ground_truth)
            top3_match = any(_disease_matches(p["disease"], ground_truth) for p in predictions)

        if top1_match:
            correct_top1 += 1
        if top3_match:
            correct_top3 += 1

        detail = {
            "file": fname,
            "patient_id": pid,
            "patient_ref": pref,
            "consultation_id": cid,
            "ground_truth": ground_truth,
            "symptoms_found": symptoms,
            "predictions": [p["disease"] for p in predictions],
            "scores": [p["score"] for p in predictions],
            "top1_correct": top1_match,
            "top3_correct": top3_match,
        }
        details.append(detail)

        if progress_callback:
            progress_callback(idx + 1, total, f"Seeded {fname}")

    top1_accuracy = round((correct_top1 / total) * 100, 1) if total > 0 else 0.0
    top3_accuracy = round((correct_top3 / total) * 100, 1) if total > 0 else 0.0

    results = {
        "top1_accuracy": top1_accuracy,
        "top3_accuracy": top3_accuracy,
        "total": total,
        "correct_top1": correct_top1,
        "correct_top3": correct_top3,
        "seeded_patients": seeded_patients,
        "method": "phi3+seeded" if use_phi3 else "keyword+seeded",
        "timestamp": datetime.utcnow().isoformat(),
        "details": details,
    }

    # Cache results
    with open(_RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    logger.info(
        f"Seed & Benchmark complete: {seeded_patients} patients seeded, "
        f"Top-1 = {top1_accuracy}%, Top-3 = {top3_accuracy}%"
    )
    return results


# ===========================================================================
# LIGHTWEIGHT BENCHMARK  (no DB writes, just calculates accuracy)
# ===========================================================================

def run_benchmark(use_phi3: bool = False, progress_callback=None) -> dict:
    """
    Lightweight benchmark — does NOT write to the database.
    Use seed_and_benchmark() to also populate the DB.
    """
    import engine

    engine.init_models()

    files = sorted(
        [f for f in os.listdir(_DISEASE_DIR) if f.endswith(".txt")],
        key=lambda x: int(re.search(r"(\d+)", x).group(1)) if re.search(r"(\d+)", x) else 0,
    )

    total = len(files)
    correct_top1 = 0
    correct_top3 = 0
    details = []

    for idx, fname in enumerate(files):
        filepath = os.path.join(_DISEASE_DIR, fname)
        conversation, ground_truth = _parse_ground_truth_file(filepath)

        if not ground_truth:
            continue

        if use_phi3:
            extracted = engine.extract_clinical_data(conversation)
        else:
            found = [s for s in engine.KNOWN_SYMPTOMS if s.lower() in conversation.lower()]
            extracted = {"symptoms": found, "_source": "keyword_benchmark"}

        symptoms = extracted.get("symptoms", [])
        predictions = engine.predict_diseases(symptoms, top_k=3)

        top1_match = False
        top3_match = False

        if predictions:
            top1_match = _disease_matches(predictions[0]["disease"], ground_truth)
            top3_match = any(_disease_matches(p["disease"], ground_truth) for p in predictions)

        if top1_match:
            correct_top1 += 1
        if top3_match:
            correct_top3 += 1

        detail = {
            "file": fname,
            "ground_truth": ground_truth,
            "symptoms_found": symptoms,
            "predictions": [p["disease"] for p in predictions],
            "scores": [p["score"] for p in predictions],
            "top1_correct": top1_match,
            "top3_correct": top3_match,
        }
        details.append(detail)

        if progress_callback:
            progress_callback(idx + 1, total, f"Tested {fname}")

    top1_accuracy = round((correct_top1 / total) * 100, 1) if total > 0 else 0.0
    top3_accuracy = round((correct_top3 / total) * 100, 1) if total > 0 else 0.0

    results = {
        "top1_accuracy": top1_accuracy,
        "top3_accuracy": top3_accuracy,
        "total": total,
        "correct_top1": correct_top1,
        "correct_top3": correct_top3,
        "method": "phi3" if use_phi3 else "keyword",
        "timestamp": datetime.utcnow().isoformat(),
        "details": details,
    }

    with open(_RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    return results


def get_cached_results() -> dict | None:
    """Load cached benchmark results if they exist."""
    if os.path.exists(_RESULTS_FILE):
        with open(_RESULTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

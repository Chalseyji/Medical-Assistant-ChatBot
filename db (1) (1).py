import os
import json
from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models import Base, Patient, Consultation, ChatMessage

# ---------------------------------------------------------------------------
# Engine / session setup
# ---------------------------------------------------------------------------
_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "medical_records.db")
DATABASE_URL = f"sqlite:///{_DB_PATH}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db():
    """Create all tables if they don't exist."""
    Base.metadata.create_all(bind=engine)


# ---------------------------------------------------------------------------
# Context manager helper
# ---------------------------------------------------------------------------
def _session():
    return SessionLocal()


# ===========================================================================
# PATIENT  operations
# ===========================================================================

def create_patient(name: str, age: int = None, gender: str = None, specialty: str = "General") -> tuple:
    """Insert a new patient. Returns (id, reference_id). Retries on ref_id collision."""
    from models import _gen_ref
    for attempt in range(10):
        db = _session()
        try:
            ref = _gen_ref()
            p = Patient(name=name, age=age, gender=gender, specialty=specialty, reference_id=ref)
            db.add(p)
            db.commit()
            db.refresh(p)
            return p.id, p.reference_id
        except Exception:
            db.rollback()
            if attempt == 9:
                raise
        finally:
            db.close()


def get_all_patients():
    db = _session()
    try:
        return db.query(Patient).order_by(Patient.created_at.desc()).all()
    finally:
        db.close()


def get_patient(patient_id: int):
    db = _session()
    try:
        return db.query(Patient).filter(Patient.id == patient_id).first()
    finally:
        db.close()

def delete_patient(patient_id: int):
    """Delete a patient and cascade delete all their consultations and messages."""
    db = _session()
    try:
        p = db.query(Patient).filter(Patient.id == patient_id).first()
        if p:
            db.delete(p)
            db.commit()
    finally:
        db.close()


# ===========================================================================
# CONSULTATION  operations
# ===========================================================================

def save_consultation(patient_id: int, transcript: str, extracted: dict,
                       diseases: list, insight: str) -> int:
    """Save a completed consultation. Returns the new consultation.id."""
    db = _session()
    try:
        c = Consultation(
            patient_id=patient_id,
            transcript=transcript,
            extracted_json=json.dumps(extracted, ensure_ascii=False),
            predicted_diseases_json=json.dumps(diseases, ensure_ascii=False),
            clinical_insight=insight,
        )
        db.add(c)
        db.commit()
        db.refresh(c)
        return c.id
    finally:
        db.close()


def update_consultation(consultation_id: int, transcript: str, extracted: dict,
                         diseases: list, insight: str):
    db = _session()
    try:
        c = db.query(Consultation).filter(Consultation.id == consultation_id).first()
        if c:
            c.transcript = transcript
            c.extracted_json = json.dumps(extracted, ensure_ascii=False)
            c.predicted_diseases_json = json.dumps(diseases, ensure_ascii=False)
            c.clinical_insight = insight
            db.commit()
    finally:
        db.close()


def get_consultations_for_patient(patient_id: int):
    db = _session()
    try:
        rows = (db.query(Consultation)
                  .filter(Consultation.patient_id == patient_id)
                  .order_by(Consultation.timestamp.desc())
                  .all())
        # Detach from session so caller can use after close
        result = []
        for r in rows:
            result.append({
                "id": r.id,
                "timestamp": r.timestamp,
                "transcript": r.transcript,
                "extracted": json.loads(r.extracted_json or "{}"),
                "diseases": json.loads(r.predicted_diseases_json or "[]"),
                "insight": r.clinical_insight,
            })
        return result
    finally:
        db.close()


def get_consultation(consultation_id: int) -> dict | None:
    db = _session()
    try:
        r = db.query(Consultation).filter(Consultation.id == consultation_id).first()
        if not r:
            return None
        return {
            "id": r.id,
            "patient_id": r.patient_id,
            "timestamp": r.timestamp,
            "transcript": r.transcript,
            "extracted": json.loads(r.extracted_json or "{}"),
            "diseases": json.loads(r.predicted_diseases_json or "[]"),
            "insight": r.clinical_insight,
        }
    finally:
        db.close()


# ===========================================================================
# CHAT MESSAGE  operations
# ===========================================================================

def save_message(consultation_id: int, role: str, content: str):
    db = _session()
    try:
        msg = ChatMessage(consultation_id=consultation_id, role=role, content=content)
        db.add(msg)
        db.commit()
    finally:
        db.close()


def get_messages(consultation_id: int) -> list[dict]:
    db = _session()
    try:
        rows = (db.query(ChatMessage)
                  .filter(ChatMessage.consultation_id == consultation_id)
                  .order_by(ChatMessage.timestamp.asc())
                  .all())
        return [{"role": m.role, "content": m.content, "ts": m.timestamp} for m in rows]
    finally:
        db.close()

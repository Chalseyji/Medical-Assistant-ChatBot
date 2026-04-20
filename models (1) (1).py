from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime
import random
import string

Base = declarative_base()


def _gen_ref():
    suffix = ''.join(random.choices(string.digits, k=4))
    return f"PT-{suffix}"


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, autoincrement=True)
    reference_id = Column(String(20), unique=True, default=_gen_ref)
    name = Column(String(100), nullable=False)
    age = Column(Integer, nullable=True)
    gender = Column(String(20), nullable=True)
    specialty = Column(String(100), nullable=True, default="General")
    created_at = Column(DateTime, default=datetime.utcnow)

    consultations = relationship(
        "Consultation", back_populates="patient", cascade="all, delete-orphan"
    )


class Consultation(Base):
    __tablename__ = "consultations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    transcript = Column(Text, default="")
    extracted_json = Column(Text, default="{}")       # JSON string
    predicted_diseases_json = Column(Text, default="[]")  # JSON array
    clinical_insight = Column(Text, default="")
    timestamp = Column(DateTime, default=datetime.utcnow)

    patient = relationship("Patient", back_populates="consultations")
    messages = relationship(
        "ChatMessage", back_populates="consultation", cascade="all, delete-orphan"
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    consultation_id = Column(Integer, ForeignKey("consultations.id"), nullable=False)
    role = Column(String(20), nullable=False)   # "user" or "assistant"
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

    consultation = relationship("Consultation", back_populates="messages")

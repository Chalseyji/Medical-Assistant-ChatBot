"""
streamlit_app.py – Clinical Architect AI  (Full Frontend + Backend)
Run: streamlit run streamlit_app.py
"""

import json
import os
import sys
import time
from datetime import datetime

import streamlit as st

# ── make sure sibling modules are importable regardless of CWD ──────────────
_ROOT = os.path.dirname(os.path.abspath(__file__))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import db
import engine
import benchmark

# ═══════════════════════════════════════════════════════════════════════════
# PAGE CONFIG  (must be first Streamlit call)
# ═══════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Clinical Architect AI",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ═══════════════════════════════════════════════════════════════════════════
# GLOBAL CSS
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
/* ── Google Font ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }

/* ── Hide Streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 0 1.5rem 2rem 1.5rem !important; }

/* ══════════════════════════════════════════
   WHITE + BLUE CLEAN THEME
   ══════════════════════════════════════════ */

/* ── Global white bg ── */
.main, .stApp, [data-testid="stAppViewContainer"] {
    background: #ffffff !important;
}

/* ── Sidebar (Hidden completely for Top Nav layout) ── */
[data-testid="collapsedControl"] { display: none !important; }
[data-testid="stSidebar"] { display: none !important; }
[data-testid="stSidebar"] .block-container { padding: 0 !important; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    background: #f8faff !important;
}

/* ── Streamlit primary button → blue ── */
[data-testid="stButton"] button[kind="primary"],
.stButton button[kind="primary"],
button[data-testid="stFormSubmitButton"] {
    background: #2563eb !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    letter-spacing: 0.01em;
    transition: background 0.2s ease;
}
[data-testid="stButton"] button[kind="primary"]:hover,
button[data-testid="stFormSubmitButton"]:hover {
    background: #1d4ed8 !important;
}

/* ── Streamlit secondary button → clean outline ── */
[data-testid="stButton"] button[kind="secondary"],
.stButton button[kind="secondary"] {
    background: #ffffff !important;
    color: #2563eb !important;
    border: 1px solid #bfdbfe !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    transition: all 0.2s ease;
}
[data-testid="stButton"] button[kind="secondary"]:hover,
.stButton button[kind="secondary"]:hover {
    background: #eff6ff !important;
    border-color: #93c5fd !important;
}

/* ── Streamlit tabs → blue underline ── */
[data-testid="stTabs"] button[role="tab"] {
    color: #64748b !important;
    font-weight: 500 !important;
}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
    color: #2563eb !important;
    border-bottom-color: #2563eb !important;
    font-weight: 600 !important;
}

/* ── Input labels → gray text ── */
[data-testid="stTextInput"] label p,
[data-testid="stSelectbox"] label p,
[data-testid="stNumberInput"] label p,
[data-testid="stTextArea"] label p,
.stAudioInput label p {
    color: #475569 !important;
    font-weight: 500 !important;
}

/* ── Input fields → subtle blue focus ── */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
    border: 1px solid #dce5f5 !important;
    border-radius: 8px !important;
    background: #ffffff !important;
    color: #000000 !important;              /* 🔥 FIX */
    caret-color: #000000 !important;        /* cursor color */
    transition: border-color 0.2s ease;
}
[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {
    color: #94a3b8 !important;  /* subtle gray */
    opacity: 1 !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    border-color: #93c5fd !important;
    box-shadow: 0 0 0 3px rgba(37,99,235,0.08) !important;
}

/* ── Select boxes ── */
[data-testid="stSelectbox"] > div > div {
    border-color: #dce5f5 !important;
    border-radius: 8px !important;
}

/* ── Expander → clean ── */
[data-testid="stExpander"] {
    border: 1px solid #e8edf5 !important;
    border-radius: 10px !important;
    background: #ffffff !important;
}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p,
[data-testid="stExpander"] summary span {
    color: #0f172a !important;
    font-weight: 500 !important;
}

/* ── Cards ── */
.card {
    background: #ffffff;
    border-radius: 12px;
    border: 1px solid #e8edf5;
    padding: 1.1rem 1.2rem;
    margin-bottom: 0.9rem;
    box-shadow: 0 1px 4px rgba(37,99,235,0.04);
}
.card-sm {
    background: #ffffff;
    border-radius: 10px;
    border: 1px solid #e8edf5;
    padding: 0.8rem 1rem;
    box-shadow: 0 1px 3px rgba(37,99,235,0.03);
}

/* ── Section headings ── */
.section-title {
    font-size: 0.72rem;
    font-weight: 600;
    color: #94a3b8;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 0.5rem;
}

/* ── Badges ── */
.badge-live {
    background: #fef2f2; color: #dc2626;
    font-size: 0.62rem; font-weight: 700;
    padding: 2px 7px; border-radius: 4px;
    letter-spacing: 0.05em; text-transform: uppercase;
}
.badge-insight {
    background: #2563eb; color: #fff;
    font-size: 0.7rem; font-weight: 600;
    padding: 4px 10px; border-radius: 6px;
    letter-spacing: 0.03em;
}
.badge-phi {
    background: #1e40af; color: #fff;
    font-size: 0.62rem; font-weight: 600;
    padding: 3px 8px; border-radius: 4px;
    letter-spacing: 0.04em;
}
.badge-symptom {
    background: #eff6ff; color: #1d4ed8;
    font-size: 0.7rem; font-weight: 500;
    padding: 3px 9px; border-radius: 20px;
    display: inline-block; margin: 2px 3px 2px 0;
    border: 1px solid #bfdbfe;
}
.badge-trigger {
    background: #fffbeb; color: #92400e;
    font-size: 0.7rem; font-weight: 500;
    padding: 3px 9px; border-radius: 20px;
    display: inline-block;
    border: 1px solid #fde68a;
}

/* ── Transcript speaker labels ── */
.speaker-dr  { font-weight:700; color:#2563eb; font-size:0.72rem; }
.speaker-pt  { font-weight:700; color:#10b981; font-size:0.72rem; }
.utterance   { font-size:0.84rem; color:#334155; line-height:1.6; margin-bottom:0.5rem; }

/* ── Similarity bars ── */
.bar-outer {
    background:#e8edf5; border-radius:99px; height:6px; margin-top:5px;
}
.bar-inner {
    background: linear-gradient(90deg, #2563eb, #60a5fa);
    border-radius:99px; height:6px;
}

/* ── Chat bubbles ── */
.bubble-user {
    background:#2563eb; color:#fff; border-radius:14px 14px 2px 14px;
    padding:0.6rem 0.9rem; margin:4px 0 4px 20%;
    font-size:0.83rem; line-height:1.5;
}
.bubble-ai {
    background:#f8faff; color:#0f172a; border-radius:14px 14px 14px 2px;
    padding:0.6rem 0.9rem; margin:4px 20% 4px 0;
    font-size:0.83rem; line-height:1.5; border:1px solid #dce5f5;
}
.bubble-label {
    font-size:0.65rem; color:#94a3b8; margin:0 4px;
}

/* ── Suggested query chip ── */
.chip {
    display:inline-block; border:1px solid #bfdbfe;
    border-radius:20px; padding:4px 12px; font-size:0.75rem;
    color:#2563eb; margin:3px 4px 3px 0; cursor:pointer;
    background:#fff;
    transition: all 0.15s ease;
}
.chip:hover { background:#eff6ff; }

/* ── Nav item ── */
.nav-item {
    display:flex; align-items:center; gap:10px;
    padding:10px 16px; border-radius:8px;
    font-size:0.875rem; color:#64748b; cursor:pointer;
    margin:2px 8px; font-weight:500;
}
.nav-item:hover { background:#eff6ff; color:#2563eb; }
.nav-item.active {
    background:#eff6ff; color:#2563eb;
    border-left:3px solid #2563eb; font-weight:600;
}

/* ── Stat card ── */
.stat-card {
    background:#ffffff; border-radius:12px; border:1px solid #e8edf5;
    padding:1rem 1.2rem; text-align:center;
    box-shadow:0 1px 4px rgba(37,99,235,0.04);
}
.stat-number { font-size:2rem; font-weight:700; color:#1e40af; }
.stat-label  { font-size:0.75rem; color:#94a3b8; font-weight:500; }

/* ── Insight card → blue tinted ── */
.insight-card {
    background:#f0f7ff; border:1px solid #bfdbfe;
    border-radius:12px; padding:1rem 1.2rem; margin-top:0.6rem;
}
.ecg-card {
    background:#f0fdf4; border:1px solid #bbf7d0;
    border-radius:10px; padding:0.8rem 1rem;
}
.risk-card {
    background:#fffbeb; border:1px solid #fde68a;
    border-radius:10px; padding:0.8rem 1rem;
}

/* ── Scrollable transcript ── */
.transcript-scroll {
    max-height: 300px;
    overflow-y: auto;
    padding-right: 4px;
}

/* ── JSON viewer → dark blue ── */
.json-box {
    background:#0f1729; color:#7dd3fc;
    border-radius:8px; padding:0.8rem 1rem;
    font-family:'Cascadia Code','Fira Code',monospace; font-size:0.72rem;
    max-height:200px; overflow-y:auto;
    white-space:pre-wrap; word-break:break-all;
    border: 1px solid #1e3a5f;
}

/* ── Divider ── */
.thin-hr { border:none; border-top:1px solid #e8edf5; margin:0.7rem 0; }

/* ── Hide Streamlit form border ── */
[data-testid="stForm"] { border:none !important; padding:0; }

/* ── Scrollbar styling ── */
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: #bfdbfe; border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: #93c5fd; }

/* ── Alert / info boxes ── */
[data-testid="stAlert"] {
    border-radius: 8px !important;
    border-left: 4px solid #2563eb !important;
}

/* ── Metric Delta ── */
[data-testid="stMetricDelta"] svg { fill: #2563eb !important; }

</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# INIT  DB + Models (cached so they load only once)
# ═══════════════════════════════════════════════════════════════════════════
db.init_db()

@st.cache_resource(show_spinner="🔬 Loading AI models …")
def _load_models():
    return engine.init_models()

_load_models()

# ═══════════════════════════════════════════════════════════════════════════
# SESSION STATE  defaults
# ═══════════════════════════════════════════════════════════════════════════
DEFAULTS = {
    "page": "dashboard",
    "patient_id": None,
    "consultation_id": None,
    "transcript": "",
    "extracted": {},
    "diseases": [],
    "insight": "",
    "analysis_done": False,
    "chat": [],                  # list of {"role": "user"|"assistant", "content": "..."}
    "new_patient_name": "",
    "create_mode": False,
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ════════════════════════════════════════════════════════════════════
# HELPERS
# ════════════════════════════════════════════════════════════════════

def nav(page: str):
    st.session_state.page = page

def _nav_item(icon: str, label: str, key: str):
    active = "active" if st.session_state.page == key else ""
    if st.button(f"{icon}  {label}", key=f"nav_{key}",
                 use_container_width=True,
                 type="secondary" if active else "secondary"):
        nav(key)


def _similarity_bar(name: str, pct: float, score: float):
    width = max(2, min(100, pct))
    st.markdown(f"""
<div style='margin-bottom:0.6rem;'>
  <div style='display:flex;justify-content:space-between;align-items:center;'>
    <span style='font-size:0.83rem;font-weight:500;color:#0f172a;'>{name}</span>
    <span style='font-size:0.78rem;font-weight:600;color:#2563eb;'>{score:.2f} Similarity</span>
  </div>
  <div class="bar-outer"><div class="bar-inner" style="width:{width}%;"></div></div>
</div>
""", unsafe_allow_html=True)


def _symptom_badges(symptoms: list):
    if not symptoms:
        st.markdown("<span style='color:#94a3b8;font-size:0.78rem;'>—</span>",
                    unsafe_allow_html=True)
        return
    html = " ".join(f'<span class="badge-symptom">{s}</span>' for s in symptoms)
    st.markdown(html, unsafe_allow_html=True)


def _render_transcript(text: str):
    """Render transcript with DR/PT colour labels."""
    if not text:
        st.markdown("<p style='color:#94a3b8;font-style:italic;font-size:0.82rem;'>"
                    "No transcript yet.</p>", unsafe_allow_html=True)
        return
    lines = text.strip().split("\n")
    html_parts = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.upper().startswith("DR:") or line.upper().startswith("DR "):
            label, _, rest = line.partition(":")
            html_parts.append(
                f'<div class="utterance"><span class="speaker-dr">{label.strip()}:</span> {rest.strip()}</div>'
            )
        elif line.upper().startswith("PT:") or line.upper().startswith("PT "):
            label, _, rest = line.partition(":")
            html_parts.append(
                f'<div class="utterance"><span class="speaker-pt">{label.strip()}:</span> {rest.strip()}</div>'
            )
        else:
            html_parts.append(f'<div class="utterance">{line}</div>')
    st.markdown(
        f'<div class="transcript-scroll">{"".join(html_parts)}</div>',
        unsafe_allow_html=True,
    )


def _run_analysis(progress_bar=None, status_text=None, start_pct=0.0):
    """Run the full ML pipeline on st.session_state.transcript and update session state + DB."""
    transcript = st.session_state.transcript
    
    if progress_bar is None:
        progress_bar = st.progress(start_pct)
    if status_text is None:
        status_text = st.empty()
    
    step = (1.0 - start_pct) / 3.0

    status_text.markdown("⏳ **Extracting clinical data ...**")
    progress_bar.progress(start_pct + step * 0.5)
    extracted = engine.extract_clinical_data(transcript)
    progress_bar.progress(start_pct + step * 1.0)
    
    status_text.markdown("⏳ **Predicting differential diagnosis ...**")
    progress_bar.progress(start_pct + step * 1.5)
    diseases = engine.predict_diseases(extracted.get("symptoms", []))
    progress_bar.progress(start_pct + step * 2.0)
    
    status_text.markdown("⏳ **Generating clinical insight ...**")
    progress_bar.progress(start_pct + step * 2.5)
    top_dx = diseases[0]["disease"] if diseases else "Unknown"
    insight = engine.generate_clinical_insight(transcript, extracted, top_dx)
    progress_bar.progress(1.0)
    
    status_text.markdown("✅ **Analysis complete!**")
    
    st.session_state.extracted = extracted
    st.session_state.diseases = diseases
    st.session_state.insight = insight
    st.session_state.analysis_done = True
    if st.session_state.consultation_id:
        db.update_consultation(
            st.session_state.consultation_id, transcript, extracted, diseases, insight
        )
    else:
        cid = db.save_consultation(
            st.session_state.patient_id, transcript, extracted, diseases, insight
        )
        st.session_state.consultation_id = cid
        
    time.sleep(0.5)
    status_text.empty()
    progress_bar.empty()


def _handle_chat(user_msg: str):
    """Send a message to Phi-3 and persist both turns."""
    history = [
        {"role": m.get("role") if isinstance(m, dict) else m.role,
         "content": m.get("content") if isinstance(m, dict) else m.content}
        for m in st.session_state.chat
    ]
    with st.spinner("Phi-3 is thinking …"):
        reply = engine.chat_with_context(
            history,
            st.session_state.transcript,
            st.session_state.extracted,
            user_msg,
        )
    st.session_state.chat.append({"role": "user", "content": user_msg})
    st.session_state.chat.append({"role": "assistant", "content": reply})
    if st.session_state.consultation_id:
        db.save_message(st.session_state.consultation_id, "user", user_msg)
        db.save_message(st.session_state.consultation_id, "assistant", reply)


# ════════════════════════════════════════════════════════════════════
# TOP NAVIGATION BAR (Replaces Sidebar)
# ════════════════════════════════════════════════════════════════════

# 1. Header Row: Branding, Active Patient, and Profile
header_col1, header_col2, header_col3 = st.columns([1.2, 2, 1])

with header_col1:
    st.markdown("""
    <div style='display:flex;align-items:center;gap:10px;padding-top:6px;'>
      <div style='font-size:1.4rem;font-weight:800;color:#2563eb;letter-spacing:-0.02em;'>🩺 Clinical Architect AI</div>
    </div>
    """, unsafe_allow_html=True)

with header_col2:
    if st.session_state.patient_id:
        p = db.get_patient(st.session_state.patient_id)
        if p:
            st.markdown(f"""
            <div style='display:flex;justify-content:center;'>
                <div style='padding:6px 16px;background:#eff6ff;border-radius:20px;border:1px solid #bfdbfe;display:flex;align-items:center;gap:12px;'>
                  <span style='font-size:0.72rem;font-weight:700;color:#94a3b8;letter-spacing:0.05em;'>ACTIVE PATIENT</span>
                  <span style='font-weight:700;color:#1d4ed8;font-size:0.9rem;'>{p.name} ({p.reference_id})</span>
                </div>
            </div>""", unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style='display:flex;justify-content:center;'>
            <div style='padding:6px 16px;background:#f8faff;border-radius:20px;border:1px dashed #dce5f5;display:flex;align-items:center;'>
              <span style='font-size:0.75rem;color:#94a3b8;font-weight:500;'>No patient selected</span>
            </div>
        </div>""", unsafe_allow_html=True)

with header_col3:
    st.markdown("""
    <div style='display:flex;justify-content:flex-end;align-items:center;gap:12px;'>
        <div style='text-align:right;'>
            <div style='font-weight:700;font-size:0.85rem;color:#0f172a;'>Dr. Aris</div>
            <div style='font-size:0.68rem;font-weight:600;color:#94a3b8;letter-spacing:0.04em;'>Clinical Lead</div>
        </div>
        <div style='width:38px;height:38px;border-radius:50%;background:#1e40af;display:flex;align-items:center;justify-content:center;font-size:0.95rem;color:white;font-weight:700;box-shadow:0 2px 5px rgba(37,99,235,0.2);'>DA</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<div style='height:1.2rem;'></div>", unsafe_allow_html=True)

# 2. Main Navigation Tabs Row
pages = [
    ("📊", "Dashboard",       "dashboard"),
    ("🗂️", "Patient History",  "history"),
    ("🔬", "Diagnostics",      "diagnostics"),
    ("🧪", "Lab Results",      "lab"),
    ("⚙️", "Settings",         "settings"),
]

nav_cols = st.columns(len(pages))
for i, (icon, label, key) in enumerate(pages):
    with nav_cols[i]:
        btn_type = "primary" if st.session_state.page == key else "secondary"
        if st.button(f"{icon}  {label}", key=f"nav_{key}", use_container_width=True, type=btn_type):
            nav(key)
            st.rerun()

st.markdown("<hr style='border:none;border-top:1px solid #dce5f5;margin:0.2rem 0 1.5rem 0;'>", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════
# PAGE ROUTER
# ════════════════════════════════════════════════════════════════════
page = st.session_state.page

# ─────────────────────────────────────────
# DASHBOARD
# ─────────────────────────────────────────
if page == "dashboard":
    st.markdown("""
    <div style='padding:1.5rem 0 1rem 0;'>
      <h1 style='font-size:1.6rem;font-weight:700;color:#0f172a;margin:0;'>Dashboard</h1>
      <p style='color:#64748b;font-size:0.85rem;margin:4px 0 0 0;'>
        Overview of clinical activity
      </p>
    </div>""", unsafe_allow_html=True)

    all_patients = db.get_all_patients()
    total_patients = len(all_patients)
    total_consults = sum(
        len(db.get_consultations_for_patient(p.id)) for p in all_patients
    )

    # ── Load cached benchmark results ──
    cached_bench = benchmark.get_cached_results()
    top1_pct = cached_bench["top1_accuracy"] if cached_bench else "—"
    top3_pct = cached_bench["top3_accuracy"] if cached_bench else "—"
    bench_total = cached_bench["total"] if cached_bench else 0
    bench_method = cached_bench.get("method", "—") if cached_bench else "—"

    # ── Top-level KPI stat cards ──
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        st.markdown(f"""<div class="stat-card">
          <div class="stat-number">{total_patients}</div>
          <div class="stat-label">Total Patients</div></div>""",
          unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class="stat-card">
          <div class="stat-number">{total_consults}</div>
          <div class="stat-label">Consultations</div></div>""",
          unsafe_allow_html=True)
    with c3:
        st.markdown("""<div class="stat-card">
          <div class="stat-number" style='color:#059669;'>●</div>
          <div class="stat-label">Phi-3 Online</div></div>""",
          unsafe_allow_html=True)
    with c4:
        st.markdown("""<div class="stat-card">
          <div class="stat-number">SQLite</div>
          <div class="stat-label">Database</div></div>""",
          unsafe_allow_html=True)
    with c5:
        color5 = "#059669" if isinstance(top1_pct, (int, float)) and top1_pct >= 70 else "#dc2626" if isinstance(top1_pct, (int, float)) and top1_pct < 50 else "#1e40af"
        st.markdown(f"""<div class="stat-card" style='border:1px solid #bfdbfe;'>
          <div class="stat-number" style='color:{color5};'>{top1_pct}{'%' if isinstance(top1_pct, (int, float)) else ''}</div>
          <div class="stat-label">Top-1 Accuracy</div></div>""",
          unsafe_allow_html=True)
    with c6:
        color6 = "#059669" if isinstance(top3_pct, (int, float)) and top3_pct >= 70 else "#dc2626" if isinstance(top3_pct, (int, float)) and top3_pct < 50 else "#1e40af"
        st.markdown(f"""<div class="stat-card" style='border:1px solid #bfdbfe;'>
          <div class="stat-number" style='color:{color6};'>{top3_pct}{'%' if isinstance(top3_pct, (int, float)) else ''}</div>
          <div class="stat-label">Top-3 Accuracy</div></div>""",
          unsafe_allow_html=True)

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

    col_l, col_r = st.columns([1.5, 1])
    with col_l:
        st.markdown("""<div class="section-title">Recent Patients</div>""",
                    unsafe_allow_html=True)
        if all_patients:
            for p in all_patients[:8]:
                consults = db.get_consultations_for_patient(p.id)
                last_ts = consults[0]["timestamp"].strftime("%b %d, %Y") if consults else "—"
                if st.button(
                    f"👤  {p.name}  ·  {p.reference_id}  ·  Last: {last_ts}",
                    key=f"dash_pt_{p.id}", use_container_width=True
                ):
                    st.session_state.patient_id = p.id
                    st.session_state.consultation_id = None
                    st.session_state.analysis_done = False
                    nav("diagnostics")
                    st.rerun()
        else:
            st.info("No patients yet. Go to **Diagnostics** to start a new consultation.")

    with col_r:
        st.markdown("""<div class="section-title">Quick Start</div>""",
                    unsafe_allow_html=True)
        st.markdown("""<div class="card">
          <p style='font-size:0.82rem;color:#334155;'>
            Start a new patient consultation, type or record symptoms,
            and let the AI generate a differential diagnosis with clinical insights.
          </p></div>""", unsafe_allow_html=True)
        if st.button("➕  New Consultation", use_container_width=True, type="primary"):
            st.session_state.patient_id = None
            st.session_state.consultation_id = None
            st.session_state.analysis_done = False
            nav("diagnostics")
            st.rerun()

    # ── Benchmark Section ──────────────────────────────────────────
    st.markdown("<div style='height:1.5rem;'></div>", unsafe_allow_html=True)
    st.markdown("""<div class="section-title">Model Accuracy Benchmark</div>""", unsafe_allow_html=True)

    if cached_bench:
        bench_ts = cached_bench.get("timestamp", "—")
        st.markdown(f"""
        <div class="card">
          <div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:0.6rem;'>
            <div>
              <span style='font-weight:600;font-size:0.9rem;color:#0f172a;'>Prediction Accuracy</span>
              <span style='font-size:0.72rem;color:#94a3b8;margin-left:10px;'>on {bench_total} test conversations</span>
            </div>
            <span class='badge-phi'>Method: {bench_method.upper()}</span>
          </div>
          <div style='display:flex;gap:2rem;margin-bottom:0.8rem;'>
            <div>
              <span style='font-size:0.72rem;color:#94a3b8;font-weight:600;letter-spacing:0.05em;text-transform:uppercase;'>Top-1 Accuracy</span>
              <div style='font-size:1.6rem;font-weight:700;color:#1e40af;'>{cached_bench['top1_accuracy']}%</div>
              <span style='font-size:0.75rem;color:#64748b;'>{cached_bench['correct_top1']}/{bench_total} correct</span>
            </div>
            <div>
              <span style='font-size:0.72rem;color:#94a3b8;font-weight:600;letter-spacing:0.05em;text-transform:uppercase;'>Top-3 Accuracy</span>
              <div style='font-size:1.6rem;font-weight:700;color:#059669;'>{cached_bench['top3_accuracy']}%</div>
              <span style='font-size:0.75rem;color:#64748b;'>{cached_bench['correct_top3']}/{bench_total} correct</span>
            </div>
          </div>
          <div style='font-size:0.7rem;color:#94a3b8;'>Last run: {bench_ts}</div>
        </div>
        """, unsafe_allow_html=True)

        # Show per-disease breakdown
        with st.expander("📊 View per-disease breakdown"):
            disease_stats = {}
            for d in cached_bench.get("details", []):
                gt = d["ground_truth"]
                if gt not in disease_stats:
                    disease_stats[gt] = {"total": 0, "top1": 0, "top3": 0}
                disease_stats[gt]["total"] += 1
                if d["top1_correct"]:
                    disease_stats[gt]["top1"] += 1
                if d["top3_correct"]:
                    disease_stats[gt]["top3"] += 1

            for disease, stats in sorted(disease_stats.items()):
                t1_pct = round(stats["top1"] / stats["total"] * 100, 1)
                t3_pct = round(stats["top3"] / stats["total"] * 100, 1)
                t1_color = "#059669" if t1_pct >= 70 else "#f59e0b" if t1_pct >= 40 else "#dc2626"
                t3_color = "#059669" if t3_pct >= 70 else "#f59e0b" if t3_pct >= 40 else "#dc2626"
                st.markdown(f"""
                <div style='margin-bottom:0.7rem;padding:0.6rem 0.8rem;border:1px solid #e8edf5;border-radius:8px;'>
                  <div style='font-weight:600;font-size:0.83rem;color:#0f172a;margin-bottom:4px;'>🩺 {disease}</div>
                  <div style='display:flex;gap:1.5rem;'>
                    <span style='font-size:0.78rem;'>Top-1: <strong style='color:{t1_color};'>{t1_pct}%</strong> ({stats['top1']}/{stats['total']})</span>
                    <span style='font-size:0.78rem;'>Top-3: <strong style='color:{t3_color};'>{t3_pct}%</strong> ({stats['top3']}/{stats['total']})</span>
                  </div>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.markdown("""<div class="card">
          <p style='font-size:0.82rem;color:#64748b;text-align:center;padding:1rem 0;'>
            No benchmark results yet. Click the button below to run the accuracy test on 200 conversations.
          </p></div>""", unsafe_allow_html=True)

    # Run benchmark buttons
    st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
    bc1, bc2, bc3 = st.columns([1.2, 1, 1])
    with bc1:
        if st.button("🌱 Seed All 200 Conversations & Benchmark", use_container_width=True, type="primary"):
            pb = st.progress(0.0)
            txt = st.empty()
            txt.markdown("🌱 **Seeding all 200 conversations into the database and calculating accuracy...**")
            def _cb_seed(current, total, msg):
                pb.progress(current / total)
                txt.markdown(f"⏳ **{msg}** ({current}/{total})")
            results = benchmark.seed_and_benchmark(use_phi3=False, progress_callback=_cb_seed)
            pb.progress(1.0)
            txt.markdown(
                f"✅ **Done!** Seeded {results['seeded_patients']} patients · "
                f"Top-1: {results['top1_accuracy']}% · Top-3: {results['top3_accuracy']}%"
            )
            time.sleep(1.5)
            st.rerun()
    with bc2:
        if st.button("🚀 Benchmark Only (Fast)", use_container_width=True):
            pb = st.progress(0.0)
            txt = st.empty()
            def _cb(current, total, msg):
                pb.progress(current / total)
                txt.markdown(f"⏳ **{msg}** ({current}/{total})")
            results = benchmark.run_benchmark(use_phi3=False, progress_callback=_cb)
            pb.progress(1.0)
            txt.markdown(f"✅ **Done!** Top-1: {results['top1_accuracy']}% · Top-3: {results['top3_accuracy']}%")
            time.sleep(1)
            st.rerun()
    with bc3:
        if st.button("🧠 Benchmark Phi-3 (Slow)", use_container_width=True):
            pb = st.progress(0.0)
            txt = st.empty()
            txt.markdown("⚠️ **This will run 200 Phi-3 calls. May take 30-60 minutes.**")
            def _cb2(current, total, msg):
                pb.progress(current / total)
                txt.markdown(f"⏳ **{msg}** ({current}/{total})")
            results = benchmark.run_benchmark(use_phi3=True, progress_callback=_cb2)
            pb.progress(1.0)
            txt.markdown(f"✅ **Done!** Top-1: {results['top1_accuracy']}% · Top-3: {results['top3_accuracy']}%")
            time.sleep(1)
            st.rerun()


# ─────────────────────────────────────────
# PATIENT HISTORY
# ─────────────────────────────────────────
elif page == "history":
    st.markdown("""
    <div style='padding:1.5rem 0 0.8rem 0;'>
      <h1 style='font-size:1.6rem;font-weight:700;color:#0f172a;margin:0;'>Patient History</h1>
      <p style='color:#64748b;font-size:0.85rem;margin:4px 0 0 0;'>
        Search and review past consultations
      </p>
    </div>""", unsafe_allow_html=True)

    all_patients = db.get_all_patients()
    search = st.text_input("🔍  Search patient name or reference", placeholder="e.g. Henderson  or  PT-8829")

    filtered = all_patients
    if search:
        s = search.lower()
        filtered = [p for p in all_patients
                    if s in p.name.lower() or s in p.reference_id.lower()]

    for p in filtered:
        consults = db.get_consultations_for_patient(p.id)
        with st.expander(f"👤  {p.name}  ({p.reference_id})  ·  {p.specialty}  ·  {len(consults)} consultation(s)"):
            if not consults:
                st.write("No consultations recorded.")
            for c in consults:
                diseases = c["diseases"]
                top_dx = diseases[0]["disease"] if diseases else "—"
                ts = c["timestamp"].strftime("%b %d, %Y  %H:%M")
                st.markdown(f"""
                <div class="card-sm" style='margin-bottom:0.5rem;'>
                  <div style='display:flex;justify-content:space-between;align-items:center;'>
                    <div>
                      <span style='font-weight:600;font-size:0.83rem;color:#0f172a;'>
                        🩺 {top_dx}
                      </span>
                      <span style='color:#94a3b8;font-size:0.72rem;margin-left:8px;'>{ts}</span>
                    </div>
                  </div>
                  <div style='margin-top:4px;font-size:0.78rem;color:#64748b;'>
                    Symptoms: {", ".join(c["extracted"].get("symptoms", [])[:4]) or "—"}
                  </div>
                  {"<div style='margin-top:4px;font-size:0.75rem;color:#334155;'>"+c['insight'][:180]+"…</div>" if c.get('insight') else ""}
                </div>
                """, unsafe_allow_html=True)

                if st.button(f"Load consultation #{c['id']}", key=f"load_c_{c['id']}"):
                    st.session_state.patient_id = p.id
                    st.session_state.consultation_id = c["id"]
                    st.session_state.transcript = c["transcript"]
                    st.session_state.extracted = c["extracted"]
                    st.session_state.diseases = c["diseases"]
                    st.session_state.insight = c["insight"]
                    st.session_state.analysis_done = True
                    st.session_state.chat = db.get_messages(c["id"])
                    nav("diagnostics")
                    st.rerun()

            st.markdown("<hr class='thin-hr'>", unsafe_allow_html=True)
            if st.button(f"🗑️ Delete Patient Record", key=f"del_pt_{p.id}"):
                db.delete_patient(p.id)
                if st.session_state.patient_id == p.id:
                    for k in ["patient_id","consultation_id","transcript","extracted","diseases","insight","analysis_done","chat"]:
                        st.session_state[k] = DEFAULTS[k]
                st.rerun()


# ─────────────────────────────────────────
# DIAGNOSTICS  (main consultation view)
# ─────────────────────────────────────────
elif page == "diagnostics":

    # ── Top header bar ──────────────────────────────────────────────
    h1, h2, h3 = st.columns([3, 2, 1])
    with h1:
        whisper_status = (
            '<span style="display:inline-flex;align-items:center;gap:5px;'
            'background:#f0fdf4;border:1px solid #bbf7d0;border-radius:20px;'
            'padding:3px 10px;font-size:0.72rem;font-weight:600;color:#16a34a;">'
            '<span style="width:7px;height:7px;background:#16a34a;border-radius:50%;'
            'animation:pulse 1.5s infinite;display:inline-block;"></span>'
            'Whisper AI: Ready</span>'
            '<style>@keyframes pulse{0%,100%{opacity:1}50%{opacity:.4}}</style>'
        )
        st.markdown(whisper_status, unsafe_allow_html=True)
    with h3:
        if st.button("➕ New Consultation", type="primary", use_container_width=True):
            for k in ["patient_id","consultation_id","transcript","extracted",
                      "diseases","insight","analysis_done","chat"]:
                st.session_state[k] = DEFAULTS[k]
            st.rerun()

    st.markdown("<hr class='thin-hr'>", unsafe_allow_html=True)

    # ── Consultation header ─────────────────────────────────────────
    if st.session_state.patient_id:
        p = db.get_patient(st.session_state.patient_id)
        ref = p.reference_id if p else "—"
        specialty = p.specialty if p else "—"
        pname = p.name if p else "Unknown"
    else:
        ref, specialty, pname = "Pending", "New Consultation", "Unknown"

    hcol1, hcol2 = st.columns([3, 1])
    with hcol1:
        st.markdown(f"""
        <div style='margin-bottom:0.5rem;'>
          <h2 style='font-size:1.4rem;font-weight:700;color:#0f172a;margin:0;'>
            Active Consultation
          </h2>
          <p style='color:#64748b;font-size:0.82rem;margin:2px 0 0 0;'>
            Patient Reference: <strong style='color:#0f172a;'>#{ref}</strong>
            &nbsp;•&nbsp; {specialty}
          </p>
        </div>""", unsafe_allow_html=True)
    with hcol2:
        if st.session_state.analysis_done:
            st.markdown("""
            <div style='text-align:right;padding-top:8px;'>
              <span class='badge-insight'>⚡ AI INSIGHT READY</span>
            </div>""", unsafe_allow_html=True)

    # ── TWO COLUMN layout: [main_content | chat] ────────────────────
    main_col, chat_col = st.columns([2.8, 1.2])

    # ───────────────── MAIN CONTENT COLUMN ─────────────────────────
    with main_col:

        # ── Patient selection / creation ──
        if not st.session_state.patient_id:
            st.markdown("""<div class="card">
              <div class='section-title'>Patient Setup</div>""",
              unsafe_allow_html=True)

            all_p = db.get_all_patients()
            options = {f"{p.name} ({p.reference_id})": p.id for p in all_p}
            options = {"— Create new patient —": None, **options}

            choice = st.selectbox("Select existing patient or create new",
                                  list(options.keys()))
            if options[choice] is not None:
                if st.button("Load Patient", type="primary"):
                    st.session_state.patient_id = options[choice]
                    st.session_state.analysis_done = False
                    st.rerun()
            else:
                with st.form("new_patient_form"):
                    nc1, nc2 = st.columns(2)
                    with nc1:
                        nm = st.text_input("Full Name *", placeholder="Ex: john d, batman, etc.")
                        ag = st.number_input("Age", min_value=0, max_value=130, value=30)
                    with nc2:
                        gn = st.selectbox("Gender", ["Male", "Female", "Other"])
                        sp = st.text_input("Specialty / Department", value="", placeholder="Ex: general medicine, ent, gynae, etc.")
                    if st.form_submit_button("Create Patient & Continue", type="primary"):
                        if nm.strip():
                            pid, pref = db.create_patient(nm.strip(), ag, gn, sp or "General")
                            st.session_state.patient_id = pid
                            st.success(f"Patient created · {pref}")
                            st.rerun()
                        else:
                            st.error("Patient name is required.")
            st.markdown("</div>", unsafe_allow_html=True)

        else:
            # ── Inner layout: transcript | structured extraction ──
            tr_col, ex_col = st.columns([1.1, 1])

            # ── TRANSCRIPT PANEL ──────────────────────────────────
            with tr_col:
                st.markdown("""<div class="card">""", unsafe_allow_html=True)
                tc1, tc2, tc3 = st.columns([2, 1, 0.8])
                with tc1:
                    st.markdown("""<div style='font-weight:600;font-size:0.9rem;color:#0f172a;'>
                        Whisper Real-time Transcript</div>""", unsafe_allow_html=True)
                with tc3:
                    st.markdown("""<span class='badge-live'>LIVE</span>""",
                                unsafe_allow_html=True)
                st.markdown("<hr class='thin-hr'>", unsafe_allow_html=True)

                # Microphone or typed input
                input_tab1, input_tab2 = st.tabs(["🎙️ Record Audio", "⌨️ Type Symptoms"])

                with input_tab1:
                    audio_file = st.audio_input("Record consultation")
                    if audio_file and st.button("▶ Transcribe & Analyse", key="trans_btn",
                                                 type="primary", use_container_width=True):
                        pb = st.progress(0.0)
                        txt = st.empty()
                        txt.markdown("🎙️ **Transcribing audio...**")
                        pb.progress(0.1)
                        
                        # Save temp file
                        import tempfile
                        suffix = ".wav"
                        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                            tmp.write(audio_file.read())
                            tmp_path = tmp.name
                            
                        pb.progress(0.2)
                        text, err = engine.transcribe_audio(tmp_path)
                        try:
                            os.remove(tmp_path)
                        except Exception:
                            pass
                            
                        if err:
                            pb.empty()
                            txt.empty()
                            st.error(f"Transcription failed: {err}\n\nTip: Ensure ffmpeg is installed and restart the terminal.")
                        else:
                            st.session_state.transcript = text
                            _run_analysis(progress_bar=pb, status_text=txt, start_pct=0.3)
                            st.rerun()

                with input_tab2:
                    typed = st.text_area(
                        "Type patient symptoms / conversation",
                        value=st.session_state.transcript,
                        height=130,
                        placeholder="e.g. Patient reports fever, pelvic pain and recurrent infections for 3 days.\nBP: 140/90 mmHg. Age 50.",
                    )
                    if st.button("🔬 Analyse Symptoms", key="analyse_typed",
                                  type="primary", use_container_width=True):
                        if typed.strip():
                            st.session_state.transcript = typed.strip()
                            pb = st.progress(0.0)
                            txt = st.empty()
                            _run_analysis(progress_bar=pb, status_text=txt, start_pct=0.0)
                            st.rerun()
                        else:
                            st.warning("Please type some symptoms first.")

                st.markdown("<hr class='thin-hr'>", unsafe_allow_html=True)
                _render_transcript(st.session_state.transcript)
                st.markdown("</div>", unsafe_allow_html=True)

                # ── DIFFERENTIAL DIAGNOSIS ──────────────────────────
                st.markdown("""<div class="card">
                  <div style='font-weight:600;font-size:0.9rem;color:#0f172a;margin-bottom:0.7rem;'>
                    Differential Diagnosis Prediction
                  </div>""", unsafe_allow_html=True)

                if st.session_state.diseases:
                    for d in st.session_state.diseases:
                        _similarity_bar(d["disease"], d["similarity_pct"], d["score"])
                else:
                    st.markdown("""<p style='color:#94a3b8;font-size:0.8rem;font-style:italic;'>
                        Run analysis to see predictions.</p>""", unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)

                # ── BOTTOM ROW: Clinical Insight + ECG + Risk ───────
                if st.session_state.analysis_done:
                    st.markdown(f"""<div class="insight-card">
                      <div style='font-weight:600;color:#9a3412;font-size:0.82rem;margin-bottom:4px;'>
                        💡 Clinical Insight
                      </div>
                      <div style='font-size:0.82rem;color:#431407;line-height:1.6;'>
                        {st.session_state.insight}
                      </div>
                    </div>""", unsafe_allow_html=True)

                    extracted = st.session_state.extracted
                    vitals = extracted.get("vitals", {}) or {}
                    systolic = vitals.get("systolic")
                    diastolic = vitals.get("diastolic")
                    bp_str = f"{systolic}/{diastolic} mmHg" if systolic and diastolic else "Not recorded"

                    b1, b2 = st.columns(2)
                    with b1:
                        st.markdown(f"""<div class="ecg-card">
                          <div style='font-size:0.68rem;color:#94a3b8;font-weight:600;
                                      letter-spacing:0.06em;text-transform:uppercase;'>
                            Last ECG
                          </div>
                          <div style='font-weight:700;font-size:1rem;color:#065f46;margin-top:4px;'>
                            Normal Sinus
                          </div>
                          <div style='font-size:0.7rem;color:#94a3b8;'>Recorded on file</div>
                        </div>""", unsafe_allow_html=True)
                    with b2:
                        risk_txt = "Hypertension" if systolic and int(systolic) >= 130 else "Assess vitals"
                        st.markdown(f"""<div class="risk-card">
                          <div style='font-size:0.68rem;color:#94a3b8;font-weight:600;
                                      letter-spacing:0.06em;text-transform:uppercase;'>
                            Risk Factor
                          </div>
                          <div style='font-weight:700;font-size:1rem;color:#9a3412;margin-top:4px;'>
                            ⚠ {risk_txt}
                          </div>
                          <div style='font-size:0.7rem;color:#94a3b8;'>BP: {bp_str}</div>
                        </div>""", unsafe_allow_html=True)

            # ── STRUCTURED EXTRACTION PANEL ───────────────────────
            with ex_col:
                st.markdown("""<div class="card">""", unsafe_allow_html=True)
                exc1, exc2 = st.columns([2, 1])
                with exc1:
                    st.markdown("""<div style='font-weight:600;font-size:0.9rem;color:#0f172a;'>
                        Structured Extraction</div>""", unsafe_allow_html=True)
                with exc2:
                    st.markdown("""<span class='badge-phi'>PHI-3 INTELLIGENCE</span>""",
                                unsafe_allow_html=True)
                st.markdown("<hr class='thin-hr'>", unsafe_allow_html=True)

                if st.session_state.analysis_done and st.session_state.extracted:
                    ext = st.session_state.extracted
                    vitals = ext.get("vitals", {}) or {}

                    # Symptoms + Duration
                    sc1, sc2 = st.columns(2)
                    with sc1:
                        st.markdown("""<div class='section-title'>SYMPTOMS</div>""",
                                    unsafe_allow_html=True)
                        _symptom_badges(ext.get("symptoms", []))
                    with sc2:
                        st.markdown("""<div class='section-title'>DURATION</div>""",
                                    unsafe_allow_html=True)
                        dur = ext.get("duration") or "—"
                        st.markdown(f"""<span style='font-size:0.82rem;font-weight:500;
                                    color:#0f172a;'>{dur}</span>""",
                                    unsafe_allow_html=True)

                    st.markdown("<hr class='thin-hr'>", unsafe_allow_html=True)

                    # Vitals + Trigger
                    vc1, vc2 = st.columns(2)
                    with vc1:
                        st.markdown("""<div class='section-title'>VITALS</div>""",
                                    unsafe_allow_html=True)
                        sys_ = vitals.get("systolic")
                        dia_ = vitals.get("diastolic")
                        hr_  = vitals.get("heart_rate")
                        if sys_ and dia_:
                            st.markdown(f"""<span style='font-weight:700;font-size:0.88rem;
                                        color:#0f172a;'>BP: {sys_}/{dia_} mmHg</span>""",
                                        unsafe_allow_html=True)
                        else:
                            st.markdown("""<span style='color:#94a3b8;font-size:0.78rem;'>Not recorded</span>""",
                                        unsafe_allow_html=True)
                        if hr_:
                            st.markdown(f"""<span style='font-size:0.78rem;color:#64748b;'>
                                HR: {hr_} bpm</span>""", unsafe_allow_html=True)
                    with vc2:
                        st.markdown("""<div class='section-title'>TRIGGER</div>""",
                                    unsafe_allow_html=True)
                        trig = ext.get("trigger") or "—"
                        st.markdown(f"""<span class='badge-trigger'>{trig}</span>""",
                                    unsafe_allow_html=True)

                    st.markdown("<hr class='thin-hr'>", unsafe_allow_html=True)

                    # Chief complaint & Entity
                    if ext.get("chief_complaint"):
                        st.markdown("""<div class='section-title'>CHIEF COMPLAINT</div>""",
                                    unsafe_allow_html=True)
                        st.markdown(f"""<span style='font-size:0.82rem;color:#0f172a;'>
                            {ext.get('chief_complaint')}</span>""",
                            unsafe_allow_html=True)
                        st.markdown("<hr class='thin-hr'>", unsafe_allow_html=True)

                    # JSON payload
                    st.markdown("""<div class='section-title'>EXTRACTED JSON PAYLOAD</div>""",
                                unsafe_allow_html=True)
                    payload = {k: v for k, v in ext.items() if not k.startswith("_")}
                    st.markdown(
                        f'<div class="json-box">{json.dumps(payload, indent=2)}</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown("""
                    <div style='text-align:center;padding:2rem 0;'>
                      <div style='font-size:2rem;'>🔬</div>
                      <div style='font-size:0.82rem;color:#94a3b8;margin-top:0.5rem;'>
                        Run analysis to see structured extraction
                      </div>
                    </div>""", unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)

    # ───────────────── CHAT COLUMN ──────────────────────────────────
    with chat_col:
        st.markdown("""
        <div style='background:#fff;border:1px solid #e2e8f0;border-radius:12px;
                    padding:0.8rem 0.9rem 0.3rem;'>
          <div style='display:flex;align-items:center;gap:8px;margin-bottom:0.2rem;'>
            <div style='width:32px;height:32px;background:#1e40af;border-radius:8px;
                        display:flex;align-items:center;justify-content:center;
                        color:white;font-size:0.85rem;'>🤖</div>
            <div>
              <div style='font-weight:700;font-size:0.85rem;color:#0f172a;'>AI Assistant</div>
              <div style='font-size:0.62rem;color:#94a3b8;letter-spacing:0.06em;'>
                CLINICAL INTELLIGENCE
              </div>
            </div>
          </div>
        </div>""", unsafe_allow_html=True)

        # Chat messages area
        chat_area = st.container()
        with chat_area:
            if not st.session_state.chat:
                st.markdown("""
                <div class="bubble-ai">
                  Hello, Dr. Aris. I am analysing the live transcript.
                  You can ask me specific patient details or medical history summaries.
                </div>
                <div class="bubble-label">Phi-3 · Just now</div>
                """, unsafe_allow_html=True)
            else:
                for msg in st.session_state.chat:
                    role = msg.get("role") if isinstance(msg, dict) else msg.role
                    content = msg.get("content") if isinstance(msg, dict) else msg.content
                    if role == "user":
                        st.markdown(
                            f'<div class="bubble-user">{content}</div>'
                            '<div class="bubble-label" style="text-align:right;">You</div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            f'<div class="bubble-ai">{content}</div>'
                            '<div class="bubble-label">Phi-3</div>',
                            unsafe_allow_html=True,
                        )

        # Suggested queries
        if st.session_state.analysis_done:
            st.markdown("""<div style='font-size:0.68rem;color:#94a3b8;
                        letter-spacing:0.06em;font-weight:600;margin:6px 0 4px;'>
                SUGGESTED QUERIES</div>""", unsafe_allow_html=True)
            sq_cols = st.columns(1)
            suggestions = [
                "Summarise cardiovascular risk",
                "Check for drug interactions",
                "What are the red flags?",
                "Recommend next steps",
            ]
            for sq in suggestions:
                if st.button(f"* {sq}", key=f"sq_{sq}", use_container_width=True):
                    # Treat as a chat message
                    _handle_chat(sq)
                    st.rerun()

        st.markdown("<hr class='thin-hr'>", unsafe_allow_html=True)

        # Chat input
        with st.form("chat_form", clear_on_submit=True):
            user_msg = st.text_input("Message", placeholder="Ask Phi-3 ...",
                                      label_visibility="collapsed")
            send = st.form_submit_button("Send", use_container_width=True, type="primary")
            if send and user_msg.strip():
                _handle_chat(user_msg.strip())
                st.rerun()


# ─────────────────────────────────────────
# LAB RESULTS  (placeholder)
# ─────────────────────────────────────────
elif page == "lab":
    st.markdown("""
    <div style='padding:2rem;text-align:center;'>
      <div style='font-size:3rem;'>🧪</div>
      <h2 style='color:#0f172a;'>Lab Results</h2>
      <p style='color:#64748b;'>Lab integration coming soon.</p>
    </div>""", unsafe_allow_html=True)

# ─────────────────────────────────────────
# SETTINGS
# ─────────────────────────────────────────
elif page == "settings":
    st.markdown("""
    <div style='padding:1.5rem 0 1rem 0;'>
      <h1 style='font-size:1.6rem;font-weight:700;color:#0f172a;margin:0;'>Settings</h1>
    </div>""", unsafe_allow_html=True)

    st.markdown("""<div class="card">
      <div style='font-weight:600;margin-bottom:0.8rem;'>AI Models</div>""",
      unsafe_allow_html=True)
    st.selectbox("Phi-3 Model", ["phi3", "phi3:medium", "llama3"], index=0)
    st.selectbox("Whisper Model", ["base", "small", "medium"], index=0)
    st.toggle("Enable keyword fallback when Phi-3 fails", value=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("""<div class="card">
      <div style='font-weight:600;margin-bottom:0.8rem;'>Database</div>""",
      unsafe_allow_html=True)
    st.code(f"sqlite:///{db._DB_PATH}", language="text")
    if st.button("🗑️ Reset All Data", type="secondary"):
        st.warning("This will delete all patient records. Confirmation coming in next release.")
    st.markdown("</div>", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS  (defined after page render so st.session_state available)
# ════════════════════════════════════════════════════════════════════

def _handle_chat(user_msg: str):
    """Send a message to Phi-3 and persist both turns."""
    if not st.session_state.analysis_done:
        reply = "Please run an analysis first so I have patient context."
    else:
        history = [
            {"role": m.get("role") if isinstance(m, dict) else m.role,
             "content": m.get("content") if isinstance(m, dict) else m.content}
            for m in st.session_state.chat
        ]
        with st.spinner("Phi-3 is thinking …"):
            reply = engine.chat_with_context(
                history,
                st.session_state.transcript,
                st.session_state.extracted,
                user_msg,
            )

    st.session_state.chat.append({"role": "user", "content": user_msg})
    st.session_state.chat.append({"role": "assistant", "content": reply})

    # Persist to DB if consultation exists
    if st.session_state.consultation_id:
        db.save_message(st.session_state.consultation_id, "user", user_msg)
        db.save_message(st.session_state.consultation_id, "assistant", reply)

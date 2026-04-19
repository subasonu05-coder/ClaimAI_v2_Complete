# 🏥 AI Prior Authorization & Claims Automation Platform

A full-stack healthcare claims system with AI-driven decisions using
OCR → NLP → RAG → Rule Engine, cross-validated against your EHR dataset.

---

## 📁 Project Structure

```
project/
├── backend/
│   ├── main.py                  ← FastAPI app entry point
│   ├── requirements.txt
│   ├── database/
│   │   ├── db.py                ← SQLite connection & session
│   │   └── models.py            ← ORM models (claims table)
│   ├── routes/
│   │   ├── hospital.py          ← /hospital/* endpoints
│   │   ├── insurer.py           ← /insurer/* endpoints
│   │   └── patient.py           ← /patient/* endpoints
│   ├── services/
│   │   ├── ehr_service.py       ← EHR.csv lookup by patientunitstayid
│   │   └── claim_service.py     ← Claim CRUD helpers
│   ├── ai_engine/
│   │   ├── ocr.py               ← doctr + pytesseract OCR
│   │   ├── nlp.py               ← spaCy entity extraction
│   │   ├── rag.py               ← FAISS policy retrieval
│   │   ├── rules.py             ← Decision rule engine
│   │   ├── explain.py           ← Human-readable explanations
│   │   └── pipeline.py          ← Full AI pipeline orchestrator
│   └── storage/
│       ├── EHR.csv              ← Your patient dataset
│       ├── uploads/             ← Uploaded claim documents
│       └── policies/            ← Optional policy PDFs for RAG
└── frontend/
    ├── index.html               ← Landing / role selector
    ├── hospital.html            ← Hospital Admin portal
    ├── insurer.html             ← Insurance Reviewer dashboard
    ├── patient.html             ← Patient claim tracker
    ├── style.css                ← Global stylesheet
    └── script.js                ← Shared JS utilities
```

---

## ⚙️ Setup & Installation

### 1. Create a Python virtual environment

```bash
cd project/backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Download spaCy language model

```bash
python -m spacy download en_core_web_sm
```

### 4. (Optional) Add policy PDFs

Drop any insurance policy PDF files into:
```
backend/storage/policies/
```
The RAG module will auto-index them on startup.

---

## 🚀 Running the Backend

```bash
cd project/backend
uvicorn main:app --reload
```

API will be live at: **http://localhost:8000**

Interactive API docs: **http://localhost:8000/docs**

---

## 🌐 Running the Frontend

Open any HTML file directly in your browser, or serve with:

```bash
cd project/frontend
python -m http.server 5500
```

Then visit: **http://localhost:5500**

---

## 🔄 AI Decision Logic

| Condition                              | Decision    |
|----------------------------------------|-------------|
| Patient in EHR + all docs + covered procedure | **APPROVED** |
| Patient ID not in EHR                  | **REJECTED** |
| Procedure excluded by policy           | **REJECTED** |
| Missing critical documents             | **REJECTED** |
| Diagnosis mismatch with EHR            | **REVIEW**   |
| Unclear/unreadable documents           | **REVIEW**   |
| Procedure coverage unclear             | **REVIEW**   |

---

## 🧪 Sample Patient IDs (from EHR.csv)

| Patient ID | Diagnosis                        |
|------------|----------------------------------|
| 210014     | Hypertension (CVA)               |
| 200026     | Ablation / cardiac conduction    |
| 221131     | Carotid Endarterectomy           |
| 221215     | Myocardial Infarction (MI)       |

---

## 📡 Key API Endpoints

| Method | Endpoint                        | Description               |
|--------|---------------------------------|---------------------------|
| GET    | /hospital/patient/{id}          | Look up EHR record        |
| POST   | /hospital/submit-claim          | Submit claim + AI pipeline|
| GET    | /insurer/claims                 | All claims dashboard      |
| POST   | /insurer/review/{id}            | Approve / Reject claim    |
| GET    | /patient/claims/{patient_id}    | Patient's claim list      |
| GET    | /patient/status/{claim_id}      | Single claim status       |

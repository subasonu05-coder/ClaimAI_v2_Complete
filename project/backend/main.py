"""
Main FastAPI application — v2 with auth, policies, patients, chatbot.
Run: uvicorn main:app --reload
"""
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database.db     import init_db
from routes.auth     import router as auth_router
from routes.hospital import router as hospital_router
from routes.insurer  import router as insurer_router
from routes.patient  import router as patient_router
from routes.policy   import router as policy_router
from routes.patient_mgmt import router as patient_mgmt_router
from routes.chatbot  import router as chatbot_router

logging.basicConfig(level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s")

app = FastAPI(
    title="AI Prior Authorization & Claims Platform v2",
    description="Healthcare claims with Auth, OCR, NLP, RAG, XAI, Chatbot",
    version="2.0.0",
)

app.add_middleware(CORSMiddleware, allow_origins=["*"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def on_startup():
    init_db()
    try:
        from ai_engine.rag import load_policies
        load_policies()
    except Exception as e:
        logging.warning(f"Policy index skipped: {e}")

app.include_router(auth_router)
app.include_router(hospital_router)
app.include_router(insurer_router)
app.include_router(patient_router)
app.include_router(policy_router)
app.include_router(patient_mgmt_router)
app.include_router(chatbot_router)

@app.get("/")
def root():
    return {"status": "running", "version": "2.0", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "ok"}

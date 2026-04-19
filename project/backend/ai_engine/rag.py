"""
RAG Module: Loads insurance policy PDFs, indexes them with FAISS + sentence-transformers,
and retrieves relevant clauses for a given diagnosis/procedure query.
"""
import os
import logging
import pickle
from typing import List, Tuple

logger = logging.getLogger(__name__)

POLICIES_DIR = os.path.join(os.path.dirname(__file__), "..", "storage", "policies")
INDEX_CACHE  = os.path.join(os.path.dirname(__file__), "..", "storage", "faiss_index.pkl")

# In-memory state
_chunks: List[str] = []
_index = None
_model = None


# ── Built-in default policy clauses (used when no PDF is uploaded) ────────────
DEFAULT_POLICY_CLAUSES = [
    "MRI is covered under standard diagnostic procedures when prescribed by a licensed physician.",
    "CT scan is covered for emergency and elective diagnoses.",
    "Cardiac surgeries including bypass and stent placement are fully covered.",
    "Hypertension treatment including medication and hospitalization is covered.",
    "Diabetes management, insulin, and related hospitalizations are covered.",
    "Stroke rehabilitation and acute treatment are covered.",
    "Myocardial infarction emergency treatment is fully covered.",
    "Renal failure and dialysis are covered under chronic illness clause.",
    "Experimental procedures and cosmetic surgeries are NOT covered.",
    "Pre-existing conditions disclosed at enrollment are covered after 2 years.",
    "Emergency admissions are covered regardless of pre-authorization.",
    "All claims must include: prescription, lab report, and discharge summary.",
    "Policy expires annually; claims filed after expiry are rejected.",
    "Identity mismatch between claim and EHR records triggers automatic rejection.",
    "Ablation and cardiac mapping procedures are covered.",
    "Endarterectomy (carotid) is covered under vascular surgery.",
    "Appendectomy is covered as emergency surgical procedure.",
    "Cancer treatments including chemotherapy are covered up to policy limit.",
    "Pneumonia hospitalization is covered including ICU stay.",
    "Orthopedic procedures including fracture fixation are covered.",
]


def _load_sentence_model():
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            _model = SentenceTransformer("all-MiniLM-L6-v2")
            logger.info("[RAG] SentenceTransformer loaded.")
        except Exception as e:
            logger.warning(f"[RAG] SentenceTransformer unavailable: {e}")
    return _model


def _build_index(texts: List[str]):
    """Build a FAISS index from a list of text chunks."""
    global _index, _chunks
    try:
        import faiss
        import numpy as np
        model = _load_sentence_model()
        if model is None:
            return
        embeddings = model.encode(texts, show_progress_bar=False).astype("float32")
        dim = embeddings.shape[1]
        idx = faiss.IndexFlatL2(dim)
        idx.add(embeddings)
        _index = idx
        _chunks = texts
        # Cache to disk
        with open(INDEX_CACHE, "wb") as f:
            pickle.dump({"chunks": _chunks, "embeddings": embeddings}, f)
        logger.info(f"[RAG] FAISS index built with {len(texts)} chunks.")
    except Exception as e:
        logger.warning(f"[RAG] FAISS index build failed: {e}")


def load_policies():
    """Load policy PDFs from storage/policies/ and build the FAISS index."""
    global _chunks, _index
    texts = list(DEFAULT_POLICY_CLAUSES)  # always include defaults

    # Extract text from any uploaded policy PDFs
    pdf_files = [f for f in os.listdir(POLICIES_DIR) if f.lower().endswith(".pdf")]
    for pdf_file in pdf_files:
        path = os.path.join(POLICIES_DIR, pdf_file)
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(path)
            for page in doc:
                page_text = page.get_text()
                # Chunk into ~200-char segments
                for i in range(0, len(page_text), 200):
                    chunk = page_text[i:i+200].strip()
                    if chunk:
                        texts.append(chunk)
            logger.info(f"[RAG] Loaded policy PDF: {pdf_file}")
        except Exception as e:
            logger.warning(f"[RAG] Could not read {pdf_file}: {e}")

    _chunks = texts
    _build_index(texts)


def query_policy(diagnosis: str, procedure: str, top_k: int = 5) -> str:
    """
    Retrieve the most relevant policy clauses for a given diagnosis + procedure.
    Falls back to keyword matching if FAISS is unavailable.
    """
    if not _chunks:
        load_policies()

    query = f"{diagnosis} {procedure}".strip().lower()

    # ── FAISS semantic search ──────────────────────────────────────────────
    if _index is not None:
        try:
            import numpy as np
            model = _load_sentence_model()
            if model:
                q_emb = model.encode([query], show_progress_bar=False).astype("float32")
                distances, indices = _index.search(q_emb, min(top_k, len(_chunks)))
                results = [_chunks[i] for i in indices[0] if i < len(_chunks)]
                return " | ".join(results)
        except Exception as e:
            logger.warning(f"[RAG] FAISS query failed: {e}")

    # ── Keyword fallback ───────────────────────────────────────────────────
    query_words = set(query.split())
    scored = []
    for clause in _chunks:
        overlap = len(query_words & set(clause.lower().split()))
        scored.append((overlap, clause))
    scored.sort(reverse=True)
    top = [c for _, c in scored[:top_k] if c]
    return " | ".join(top) if top else "No relevant policy clauses found."

"""
OCR Module: Extracts raw text from uploaded documents (PDF/images).
Primary: doctr | Fallback: pytesseract | Final fallback: plain text read
"""
import os
import logging

logger = logging.getLogger(__name__)


def extract_text_from_file(filepath: str) -> str:
    """
    Extract text from a PDF or image file.
    Tries doctr first, then pytesseract, then raw text read.
    """
    ext = os.path.splitext(filepath)[1].lower()

    # ── 1. Try doctr (deep-learning OCR) ──────────────────────────────────
    try:
        from doctr.io import DocumentFile
        from doctr.models import ocr_predictor

        if ext == ".pdf":
            doc = DocumentFile.from_pdf(filepath)
        else:
            doc = DocumentFile.from_images(filepath)

        model = ocr_predictor(pretrained=True)
        result = model(doc)

        # Flatten all detected words into a single string
        lines = []
        for page in result.pages:
            for block in page.blocks:
                for line in block.lines:
                    lines.append(" ".join([w.value for w in line.words]))
        text = "\n".join(lines)
        if text.strip():
            logger.info("[OCR] doctr succeeded.")
            return text.strip()
    except Exception as e:
        logger.warning(f"[OCR] doctr failed: {e}. Trying pytesseract...")

    # ── 2. Fallback: pytesseract ───────────────────────────────────────────
    try:
        from PIL import Image
        import pytesseract

        if ext == ".pdf":
            import fitz  # PyMuPDF
            doc = fitz.open(filepath)
            pages_text = []
            for page in doc:
                pix = page.get_pixmap(dpi=200)
                img_path = filepath + f"_page{page.number}.png"
                pix.save(img_path)
                pages_text.append(pytesseract.image_to_string(Image.open(img_path)))
                os.remove(img_path)
            text = "\n".join(pages_text)
        else:
            text = pytesseract.image_to_string(Image.open(filepath))

        if text.strip():
            logger.info("[OCR] pytesseract succeeded.")
            return text.strip()
    except Exception as e:
        logger.warning(f"[OCR] pytesseract failed: {e}. Trying plain text read...")

    # ── 3. Final fallback: plain text (for .txt uploads) ──────────────────
    try:
        with open(filepath, "r", errors="ignore") as f:
            text = f.read()
        if text.strip():
            logger.info("[OCR] Plain text read succeeded.")
            return text.strip()
    except Exception as e:
        logger.error(f"[OCR] All methods failed: {e}")

    return ""

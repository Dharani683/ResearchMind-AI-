import logging
import fitz  # PyMuPDF

logger = logging.getLogger(__name__)

def extract_text_from_pdf(pdf_path: str, document_id: str) -> dict:
    """
    Reads a PDF, extracts text page-by-page, preserves 1-based page numbers,
    and ignores empty pages.
    """
    logger.info("Starting text extraction for document %s from %s", document_id, pdf_path)
    try:
        # Open PDF file using PyMuPDF
        doc = fitz.open(pdf_path)
    except Exception as exc:
        logger.error("Failed to open PDF file at %s: %s", pdf_path, exc)
        raise ValueError("Corrupted or unreadable PDF file.") from exc

    if len(doc) == 0:
        logger.error("PDF file has 0 pages: %s", pdf_path)
        raise ValueError("Empty PDF file.")

    pages = []
    for page_idx in range(len(doc)):
        try:
            page = doc.load_page(page_idx)
            text = page.get_text().strip()
            if text:
                pages.append({
                    "page_number": page_idx + 1,
                    "text": text
                })
        except Exception as exc:
            logger.error("Failed to extract page %d of document %s: %s", page_idx + 1, document_id, exc)
            raise ValueError(f"Failed to extract text from page {page_idx + 1}") from exc

    if not pages:
        logger.warning("No readable text found in PDF document: %s", document_id)
        raise ValueError("Unreadable PDF: No text could be extracted.")

    logger.info("Extraction complete: %d pages with text extracted for document %s", len(pages), document_id)
    return {
        "document_id": document_id,
        "pages": pages
    }

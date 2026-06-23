import logging
from app.core.database import get_supabase
from app.core.llm import generate_llm_response
from app.services.citation_service import calculate_confidence, format_citations
from app.core.json_helper import safe_parse_gemini_json

logger = logging.getLogger(__name__)

_NOTES_FALLBACK = {
    "quick_notes": [],
    "detailed_notes": [],
    "revision_notes": [],
}

def generate_study_notes(document_id: str, user_id: str) -> dict:
    """
    Generates Quick Notes, Detailed Notes, and Revision Notes for a document using Gemini,
    saving the result in study_notes table.
    """
    logger.info("Generating study notes for document %s", document_id)
    supabase = get_supabase()

    # Verify ownership
    try:
        doc_check = (
            supabase.table("documents")
            .select("id")
            .eq("id", document_id)
            .eq("user_id", user_id)
            .execute()
        )
        if not doc_check.data:
            raise ValueError("Document not found or access denied.")
    except ValueError:
        raise
    except Exception as exc:
        logger.error("Failed to verify document ownership: %s", exc)
        raise ValueError("Database validation error.") from exc

    # 1. Fetch document chunks
    try:
        chunks_res = (
            supabase.table("document_chunks")
            .select("id, page_number, chunk_index, chunk_text")
            .eq("document_id", document_id)
            .order("chunk_index", desc=False)
            .limit(15)
            .execute()
        )
        chunks = chunks_res.data
    except Exception as exc:
        logger.error("Failed to retrieve chunks for study notes: %s", exc)
        raise ValueError(f"Retrieval failure: {str(exc)}") from exc

    if not chunks:
        raise ValueError("No chunks found or document not indexed.")

    # 2. Format context
    context_lines = []
    for c in chunks:
        context_lines.append(
            f"[Source: Page {c['page_number']}, Chunk Index {c['chunk_index']}]\n{c['chunk_text']}"
        )
    context_str = "\n\n".join(context_lines)

    # 3. Formulate Prompt
    prompt = (
        "You are an expert educator.\n\n"
        "Analyze the provided document context below and generate high-quality study notes in JSON format.\n\n"
        "CONTEXT:\n"
        f"{context_str}\n\n"
        "INSTRUCTIONS:\n"
        "Output ONLY a raw JSON object matching the exact structure below. Do not include markdown decorations.\n\n"
        "REQUIRED JSON STRUCTURE:\n"
        "{\n"
        '  "quick_notes": [\n'
        '    "Bullet point summarizing a key takeaway...",\n'
        '    "Another quick takeaway..."\n'
        "  ],\n"
        '  "detailed_notes": [\n'
        '    "Thorough explanation of a major section or subject (Page X)...",\n'
        '    "Detailed breakdown of experimental results or facts..."\n'
        "  ],\n"
        '  "revision_notes": [\n'
        '    "Key equation, definition, or summary phrase for quick revision...",\n'
        '    "Exam tip / key concept..."\n'
        "  ]\n"
        "}\n"
    )

    # 4. Call Gemini
    try:
        response_text = generate_llm_response(prompt)
    except Exception as exc:
        logger.exception("Failed to call LLM for study notes: %s", exc)
        raise ValueError(f"LLM generation failure: {str(exc)}") from exc

    notes_data = safe_parse_gemini_json(response_text, fallback_structure=dict(_NOTES_FALLBACK))
    if not notes_data.get("quick_notes") and not notes_data.get("detailed_notes"):
        notes_data["quick_notes"] = [response_text]
        logger.warning("Study notes used fallback structure due to JSON parse failure.")

    # 5. Citations and Confidence
    sources_list = []
    for c in chunks:
        sources_list.append({
            "page_number": int(c["page_number"]),
            "chunk_index": int(c["chunk_index"]),
            "score": 0.88
        })
    
    formatted_sources = format_citations(sources_list)
    confidence = calculate_confidence(sources_list)

    notes_data["sources"] = formatted_sources
    notes_data["confidence"] = confidence

    # 6. Save in Supabase
    try:
        db_data = {
            "user_id": user_id,
            "document_id": document_id,
            "notes_type": "notes",
            "content": notes_data
        }
        supabase.table("study_notes").insert(db_data).execute()
    except Exception as exc:
        logger.error("Failed to store study notes in database: %s", exc)

    return notes_data

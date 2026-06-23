import logging
from app.core.database import get_supabase
from app.core.llm import generate_llm_response
from app.services.citation_service import calculate_confidence, format_citations
from app.core.json_helper import safe_parse_gemini_json

logger = logging.getLogger(__name__)

_INTERVIEW_FALLBACK = {
    "beginner": [],
    "intermediate": [],
    "advanced": [],
}

def generate_interview_questions(document_id: str, user_id: str) -> dict:
    """
    Generates Beginner, Intermediate, and Advanced interview questions based on the document chunks,
    saving the result in the research_reports table with report_type='interview_questions'.
    """
    logger.info("Generating interview questions for document %s", document_id)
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
        logger.error("Failed to retrieve chunks for interview questions: %s", exc)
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
        "You are a technical interviewer recruiting for a high-performing research and engineering team.\n\n"
        "Analyze the provided document context below and generate beginner, intermediate, and advanced interview questions in JSON format.\n\n"
        "CONTEXT:\n"
        f"{context_str}\n\n"
        "INSTRUCTIONS:\n"
        "Output ONLY a raw JSON object matching the exact structure below. Do not include markdown decorations.\n"
        "Each question MUST contain a clear question, a detailed correct answer, and a citation source matching 'Page X' where the answer was found.\n\n"
        "REQUIRED JSON STRUCTURE:\n"
        "{\n"
        '  "beginner": [\n'
        "    {\n"
        '      "question": "What is the primary objective of this architecture?",\n'
        '      "answer": "The primary objective is...",\n'
        '      "source": "Page 1"\n'
        "    }\n"
        "  ],\n"
        '  "intermediate": [\n'
        "    {\n"
        '      "question": "How does the self-attention mechanism operate here?",\n'
        '      "answer": "It operates by...",\n'
        '      "source": "Page 3"\n'
        "    }\n"
        "  ],\n"
        '  "advanced": [\n'
        "    {\n"
        '      "question": "What are the exact mathematical constraints of this model?",\n'
        '      "answer": "The constraints are defined as...",\n'
        '      "source": "Page 5"\n'
        "    }\n"
        "  ]\n"
        "}\n"
    )

    # 4. Call Gemini
    try:
        response_text = generate_llm_response(prompt)
    except Exception as exc:
        logger.exception("Failed to call LLM for interview questions: %s", exc)
        raise ValueError(f"LLM generation failure: {str(exc)}") from exc

    questions_data = safe_parse_gemini_json(response_text, fallback_structure=dict(_INTERVIEW_FALLBACK))
    if not questions_data.get("beginner") and not questions_data.get("intermediate"):
        questions_data["beginner"] = [{"question": response_text, "answer": "", "source": ""}]
        logger.warning("Interview questions used fallback structure due to JSON parse failure.")

    # 5. Citations and Confidence
    sources_list = []
    for c in chunks:
        sources_list.append({
            "page_number": int(c["page_number"]),
            "chunk_index": int(c["chunk_index"]),
            "score": 0.85
        })
    
    formatted_sources = format_citations(sources_list)
    confidence = calculate_confidence(sources_list)

    questions_data["sources"] = formatted_sources
    questions_data["confidence"] = confidence

    # 6. Save in Supabase
    try:
        db_data = {
            "user_id": user_id,
            "document_id": document_id,
            "report_type": "interview_questions",
            "content": questions_data
        }
        supabase.table("research_reports").insert(db_data).execute()
    except Exception as exc:
        logger.error("Failed to store interview questions in database: %s", exc)

    return questions_data

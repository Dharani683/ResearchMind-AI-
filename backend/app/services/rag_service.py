import logging
from app.services.retrieval_service import retrieve_relevant_chunks
from app.core.llm import generate_llm_response

logger = logging.getLogger(__name__)

def generate_rag_answer(document_id: str, question: str) -> tuple[str, list[dict]]:
    """
    Retrieves chunks, builds context, formats the prompt, and queries Gemini.
    Returns (answer, sources).
    """
    logger.info("Starting RAG process for document %s, question: %s", document_id, question)
    
    # Retrieve relevant chunks
    try:
        sources = retrieve_relevant_chunks(document_id, question, k=5)
    except FileNotFoundError as exc:
        logger.error("FAISS index or metadata files missing: %s", exc)
        raise ValueError(f"FAISS index or metadata not found for this document: {str(exc)}") from exc
    except Exception as exc:
        logger.error("Failed to retrieve chunks: %s", exc)
        raise ValueError(f"Retrieval failure: {str(exc)}") from exc

    # Handle no matching chunks / empty documents
    if not sources:
        logger.warning("No matching chunks retrieved for document %s", document_id)
        return "I could not find that information in the uploaded documents.", []

    # Build context from chunks
    context_parts = []
    for s in sources:
        context_parts.append(f"[Page {s['page_number']}]: {s['chunk_text']}")
    context_str = "\n\n".join(context_parts)

    # Build standard prompt
    prompt = (
        "You are a research assistant.\n\n"
        "Answer only using the provided context.\n\n"
        "If information is not present, say:\n"
        "\"I could not find that information in the uploaded documents.\"\n\n"
        f"Context:\n{context_str}\n\n"
        f"Question:\n{question}\n\n"
        "Answer:"
    )

    # Generate response
    try:
        answer = generate_llm_response(prompt)
    except Exception as exc:
        logger.exception("Gemini API call failed in RAG service: %s", exc)
        raise ValueError(f"Gemini API failure: {str(exc)}") from exc

    return answer, sources

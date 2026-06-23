import logging
from app.core.database import get_supabase
from app.services.embedding_service import generate_embeddings
from app.services.faiss_service import save_faiss_index

logger = logging.getLogger(__name__)

def process_vector_indexing(document_id: str) -> dict:
    """
    Fetches chunks for a document from Supabase, generates embeddings,
    builds the FAISS index, saves index and metadata, and updates document status to 'indexed'.
    """
    logger.info("Initializing vector indexing process for document %s", document_id)
    supabase = get_supabase()

    # 9. Handle invalid document ID and fetch document metadata
    try:
        doc_check = supabase.table("documents").select("id").eq("id", document_id).execute()
        if not doc_check.data:
            logger.error("Document with id %s not found in database", document_id)
            raise ValueError("Document not found.")
    except ValueError:
        raise
    except Exception as exc:
        logger.error("Database query error looking up document %s: %s", document_id, exc)
        raise ValueError("Database retrieval error.") from exc

    # Fetch document chunks
    try:
        chunks_res = (
            supabase.table("document_chunks")
            .select("*")
            .eq("document_id", document_id)
            .order("chunk_index", desc=False)
            .execute()
        )
        chunks = chunks_res.data
    except Exception as exc:
        logger.error("Database query error looking up chunks for document %s: %s", document_id, exc)
        raise ValueError("Database retrieval error.") from exc

    if not chunks:
        logger.warning("No chunks found in database for document %s", document_id)
        raise ValueError("No chunks found.")

    # Prepare texts and metadata
    texts = [c["chunk_text"] for c in chunks]
    metadata = [
        {
            "chunk_id": str(c["id"]),
            "document_id": str(c["document_id"]),
            "page_number": int(c["page_number"]),
            "chunk_index": int(c["chunk_index"]),
            "chunk_text": str(c["chunk_text"])
        }
        for c in chunks
    ]

    # Generate embeddings
    try:
        embeddings = generate_embeddings(texts)
    except Exception as exc:
        logger.error("Failed to generate embeddings during indexing: %s", exc)
        raise ValueError("Embedding generation failure.") from exc

    # Build and save index/metadata
    try:
        index_path, _ = save_faiss_index(document_id, embeddings, metadata)
    except Exception as exc:
        logger.error("Failed to save FAISS index for document %s: %s", document_id, exc)
        raise ValueError("FAISS index save failure.") from exc

    # Update document status to "indexed"
    try:
        supabase.table("documents").update({"status": "indexed"}).eq("id", document_id).execute()
    except Exception as exc:
        logger.error("Failed to update document status to indexed in database for document %s: %s", document_id, exc)
        raise ValueError("Database status update failure.") from exc

    logger.info("Successfully completed vector indexing for document %s", document_id)
    return {
        "message": "Document indexed successfully",
        "document_id": document_id,
        "chunks_indexed": len(chunks),
        "index_path": index_path,
        "status": "indexed"
    }

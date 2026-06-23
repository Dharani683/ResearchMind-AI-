import os
import logging
from app.core.database import get_supabase
from app.services.pdf_processor import extract_text_from_pdf
from app.services.chunker import generate_chunks

logger = logging.getLogger(__name__)

def process_document(document_id: str, file_path: str) -> dict:
    """
    Coordinates the text extraction, text splitting (chunking), and chunk storage pipeline.
    Saves document chunks and updates the status of the document metadata.
    """
    logger.info("Triggering document processor for document_id: %s", document_id)
    supabase = get_supabase()

    # Mark document status as 'processing'
    try:
        supabase.table("documents").update({"status": "processing"}).eq("id", document_id).execute()
    except Exception as exc:
        logger.error("Failed to update status to processing for document %s: %s", document_id, exc)

    try:
        if not os.path.exists(file_path):
            raise ValueError(f"Physical file not found at path: {file_path}")

        # 1. Extract PDF text
        extraction_result = extract_text_from_pdf(file_path, document_id)
        pages_processed = len(extraction_result["pages"])

        # 2. Chunk text
        chunks = generate_chunks(extraction_result)
        chunks_created = len(chunks)

        # 3. Store chunks in database
        logger.info("Saving %d chunks for document %s to database", chunks_created, document_id)
        if chunks:
            # Reprocessing safety: Delete old chunks for this document first
            try:
                supabase.table("document_chunks").delete().eq("document_id", document_id).execute()
            except Exception as del_exc:
                logger.warning("Failed to delete old chunks for document %s: %s", document_id, del_exc)

            # Batch insertion to avoid postgrest request payload limit
            batch_size = 100
            for offset in range(0, len(chunks), batch_size):
                batch = chunks[offset:offset + batch_size]
                supabase.table("document_chunks").insert(batch).execute()

        # 4. Update status and statistics in documents table
        try:
            supabase.table("documents").update({
                "status": "completed",
                "pages_processed": pages_processed,
                "chunks_created": chunks_created
            }).eq("id", document_id).execute()
        except Exception as update_exc:
            err_msg = str(update_exc)
            if "chunks_created" in err_msg or "pages_processed" in err_msg or "PGRST204" in err_msg:
                logger.warning("Database schema lacks pages_processed/chunks_created columns. Retrying update with status only.")
                try:
                    supabase.table("documents").update({
                        "status": "completed"
                    }).eq("id", document_id).execute()
                except Exception as status_only_exc:
                    logger.error("Failed to update status only: %s", status_only_exc)
                    raise
            else:
                logger.error("Failed to update document stats: %s", update_exc)
                raise

        logger.info("Successfully processed and chunked document %s", document_id)
        return {
            "document_id": document_id,
            "pages_processed": pages_processed,
            "chunks_created": chunks_created,
            "status": "completed"
        }

    except Exception as exc:
        logger.exception("Document processing failed for document %s: %s", document_id, exc)
        try:
            supabase.table("documents").update({"status": "failed"}).eq("id", document_id).execute()
        except Exception as update_exc:
            logger.error("Failed to set document status to failed for %s: %s", document_id, update_exc)
        raise

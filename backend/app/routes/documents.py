import os
import logging
import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from postgrest.exceptions import APIError

from app.core.database import get_supabase
from app.core.security import get_current_user
from app.services.document_processor import process_document
from app.services.vector_processor import process_vector_indexing
from app.services.faiss_service import check_index_status
from app.services.rag_service import generate_rag_answer
from app.services.retrieval_service import retrieve_relevant_chunks
from app.services.citation_service import format_citations, calculate_confidence
from app.services.research_agent import generate_research_report
from app.services.notes_service import generate_study_notes
from app.services.interview_service import generate_interview_questions
from app.services.multi_document_service import perform_multi_document_search, perform_multi_document_ask
from app.services.comparison_service import compare_documents, generate_multi_document_summary
from app.models.document import (
    DocumentResponse,
    DocumentUploadSummary,
    DocumentChunksResponse,
    ChunkResponse,
    DocumentIndexResponse,
    DocumentIndexStatusResponse,
    AskRequest,
    AskResponse,
    SearchRequest,
    SearchResponse,
    DocumentSourcesResponse,
    ChunkDetailResponse,
    ResearchReportResponse,
    StudyNotesResponse,
    InterviewQuestionsResponse,
    MultiSearchRequest,
    MultiSearchResponse,
    MultiAskRequest,
    MultiAskResponse,
    CompareRequest,
    CompareResponse,
    MultiSummaryRequest,
    MultiSummaryResponse
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")

def get_absolute_path(path: str) -> str:
    if not path:
        return ""
    if os.path.isabs(path):
        return path
    from app.core.config import BACKEND_DIR
    return os.path.join(str(BACKEND_DIR), path)

@router.post("/upload", response_model=DocumentUploadSummary, status_code=status.HTTP_201_CREATED)
def upload_document(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    logger.info("Upload PDF initiated by user %s: %s", current_user["email"], file.filename)
    
    # 1. Validate file extension strictly
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only PDF documents are allowed."
        )

    # 2. Validate content type strictly
    allowed_types = [
        "application/pdf",
        "application/x-pdf",
        "application/acrobat",
        "applications/vnd.pdf",
        "text/pdf",
        "text/x-pdf"
    ]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid content type. Only PDF documents are allowed."
        )

    # 3. Automatically create uploads directory if missing
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    document_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{document_id}.pdf")

    # 4. Save and validate PDF on disk (size, %PDF header validation)
    try:
        file.file.seek(0)
        content = file.file.read()
        file_size = len(content)
        
        # Verify file not empty
        if file_size == 0:
            raise ValueError("Uploaded file is empty.")
            
        # Verify PDF header
        if len(content) < 4 or content[:4] != b"%PDF":
            raise ValueError("Invalid PDF structure. File must start with %PDF header.")

        # Verify max file size (20MB)
        if file_size > 20 * 1024 * 1024:
            raise ValueError(f"File size exceeds the 20MB limit. Uploaded file is {file_size / (1024*1024):.2f}MB.")
            
        with open(file_path, "wb") as buffer:
            buffer.write(content)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        )
    except Exception as exc:
        logger.error("Failed to write uploaded PDF file to disk: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save uploaded file."
        ) from exc

    # 5. Store document metadata in Supabase documents table using relative path
    supabase = get_supabase()
    relative_path = f"uploads/{document_id}.pdf"
    try:
        doc_data = {
            "id": document_id,
            "user_id": current_user["id"],
            "file_name": file.filename,
            "file_path": relative_path,
            "file_size": file_size,
            "content_type": file.content_type or "application/pdf",
            "status": "pending",
            "pages_processed": 0,
            "chunks_created": 0
        }
        supabase.table("documents").insert(doc_data).execute()
    except APIError as exc:
        err_msg = str(exc)
        if "chunks_created" in err_msg or "pages_processed" in err_msg or "PGRST204" in err_msg:
            logger.warning("Database schema lacks pages_processed/chunks_created columns. Retrying insert without them.")
            try:
                del doc_data["pages_processed"]
                del doc_data["chunks_created"]
                supabase.table("documents").insert(doc_data).execute()
            except Exception as retry_exc:
                logger.error("Retry insert also failed: %s", retry_exc)
                if os.path.exists(file_path):
                    os.remove(file_path)
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to register document metadata in database."
                ) from retry_exc
        else:
            logger.error("Database error inserting document metadata: %s", exc)
            if os.path.exists(file_path):
                os.remove(file_path)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to register document metadata in database."
            ) from exc

    # 6. Run the processing pipeline (extraction + chunking)
    try:
        summary = process_document(document_id, file_path)
        log_activity(current_user["id"], "upload", {"file_name": file.filename, "document_id": document_id})
        return DocumentUploadSummary(**summary)
    except ValueError as exc:
        logger.warning("Validation error while processing document %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error processing document %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while extracting and chunking the document."
        ) from exc

@router.get("", response_model=List[DocumentResponse])
def list_documents(current_user: dict = Depends(get_current_user)):
    """Retrieve all uploaded documents for the current authenticated user."""
    supabase = get_supabase()
    try:
        result = (
            supabase.table("documents")
            .select("*")
            .eq("user_id", current_user["id"])
            .order("created_at", desc=True)
            .execute()
        )
        return result.data
    except Exception as exc:
        logger.error("Failed to list documents for user %s: %s", current_user["id"], exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve documents."
        ) from exc

@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: str, current_user: dict = Depends(get_current_user)):
    """Retrieve metadata of a specific document."""
    supabase = get_supabase()
    try:
        result = (
            supabase.table("documents")
            .select("*")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not result.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found."
            )
        return result.data[0]
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to retrieve document %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve document metadata."
        ) from exc

@router.get("/{document_id}/chunks", response_model=DocumentChunksResponse)
def get_document_chunks(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Retrieve all text chunks for a specific document."""
    supabase = get_supabase()
    
    # Verify ownership of document
    try:
        doc_check = (
            supabase.table("documents")
            .select("id")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Error verifying document ownership for %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error verifying document access."
        ) from exc

    # Retrieve chunks
    try:
        chunks_result = (
            supabase.table("document_chunks")
            .select("*")
            .eq("document_id", document_id)
            .order("chunk_index", desc=False)
            .execute()
        )
        
        chunks = [ChunkResponse(**c) for c in chunks_result.data]
        return DocumentChunksResponse(
            document_id=document_id,
            total_chunks=len(chunks),
            chunks=chunks
        )
    except Exception as exc:
        logger.error("Failed to retrieve chunks for document %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve document chunks."
        ) from exc

@router.post("/{document_id}/index", response_model=DocumentIndexResponse)
def index_document(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Generate sentence embeddings and build/save a local FAISS index for a document."""
    supabase = get_supabase()
    try:
        doc_check = (
            supabase.table("documents")
            .select("id")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Error verifying document ownership for %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error verifying document access."
        ) from exc

    try:
        result = process_vector_indexing(document_id)
        return DocumentIndexResponse(**result)
    except ValueError as exc:
        detail_msg = str(exc)
        status_code = status.HTTP_400_BAD_REQUEST
        if "not found" in detail_msg:
            status_code = status.HTTP_404_NOT_FOUND
        raise HTTPException(
            status_code=status_code,
            detail=detail_msg
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error during indexing for document %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while generating embeddings and building the FAISS index."
        ) from exc

@router.get("/{document_id}/index/status", response_model=DocumentIndexStatusResponse)
def get_index_status(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Retrieve embedding and FAISS index status for a specific document."""
    supabase = get_supabase()
    try:
        doc_check = (
            supabase.table("documents")
            .select("status")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )
        doc_status = doc_check.data[0]["status"]
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Error retrieving status for document %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving document status."
        ) from exc

    index_exists, metadata_exists = check_index_status(document_id)
    return DocumentIndexStatusResponse(
        document_id=document_id,
        status=doc_status,
        index_exists=index_exists,
        metadata_exists=metadata_exists
    )

@router.post("/{document_id}/ask", response_model=AskResponse)
def ask_document_question(
    document_id: str,
    payload: AskRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Allow users to ask questions about uploaded documents and receive context-aware answers using RAG.
    """
    supabase = get_supabase()
    try:
        doc_check = (
            supabase.table("documents")
            .select("id, status")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Error verifying document ownership for %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error verifying document access."
        ) from exc

    index_exists, metadata_exists = check_index_status(document_id)
    if not (index_exists and metadata_exists):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document is not indexed. Please index the document first."
        )

    try:
        answer, retrieved_sources = generate_rag_answer(document_id, payload.question)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc)
        )
    except Exception as exc:
        logger.exception("Unexpected error in RAG question answering: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while answering your question."
        ) from exc

    formatted_sources = format_citations(retrieved_sources)
    confidence = calculate_confidence(retrieved_sources)

    chat_id = None
    try:
        chat_data = {
            "user_id": current_user["id"],
            "document_id": document_id,
            "question": payload.question,
            "answer": answer
        }
        chat_res = supabase.table("chat_history").insert(chat_data).execute()
        if chat_res.data:
            chat_id = chat_res.data[0].get("id")
    except Exception as exc:
        logger.error("Failed to store chat history: %s", exc)

    if chat_id:
        try:
            citations_data = []
            for src in formatted_sources:
                citations_data.append({
                    "chat_id": chat_id,
                    "document_id": document_id,
                    "page_number": src["page_number"],
                    "chunk_index": src["chunk_index"],
                    "score": src["score"]
                })
            if citations_data:
                supabase.table("answer_citations").insert(citations_data).execute()
        except Exception as exc:
            logger.error("Failed to store answer citations: %s", exc)

    log_activity(current_user["id"], "ask", {"question": payload.question, "document_id": document_id})

    return AskResponse(answer=answer, confidence=confidence, sources=formatted_sources)

@router.post("/{document_id}/search", response_model=SearchResponse)
def search_document_chunks(
    document_id: str,
    payload: SearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Search document chunks based on a query, returning similarity search matches only.
    """
    supabase = get_supabase()
    try:
        doc_check = (
            supabase.table("documents")
            .select("id")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Error verifying document ownership for %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error verifying document access."
        ) from exc

    index_exists, metadata_exists = check_index_status(document_id)
    if not (index_exists and metadata_exists):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document is not indexed. Please index the document first."
        )

    try:
        matches = retrieve_relevant_chunks(document_id, payload.query, k=5)
    except Exception as exc:
        logger.exception("Error searching document chunks: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc)
        )

    return SearchResponse(matches=matches)

@router.get("/{document_id}/chat-history")
def get_chat_history(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Retrieve chat history for a specific document including sources and confidence.
    """
    supabase = get_supabase()
    try:
        doc_check = (
            supabase.table("documents")
            .select("id")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Error verifying document ownership for %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error verifying document access."
        ) from exc

    try:
        res = (
            supabase.table("chat_history")
            .select("*")
            .eq("document_id", document_id)
            .eq("user_id", current_user["id"])
            .order("created_at", desc=False)
            .execute()
        )
        chat_items = res.data
        if chat_items:
            chat_ids = [item["id"] for item in chat_items]
            citations_res = (
                supabase.table("answer_citations")
                .select("*")
                .in_("chat_id", chat_ids)
                .execute()
            )
            citations_by_chat = {}
            for cit in citations_res.data:
                c_id = cit["chat_id"]
                if c_id not in citations_by_chat:
                    citations_by_chat[c_id] = []
                citations_by_chat[c_id].append({
                    "page_number": cit["page_number"],
                    "chunk_index": cit["chunk_index"],
                    "score": cit["score"]
                })
            
            for item in chat_items:
                item["sources"] = citations_by_chat.get(item["id"], [])
                if item["sources"]:
                    scores = [s["score"] for s in item["sources"]]
                    item["confidence"] = round(sum(scores) / len(scores), 4)
                else:
                    item["confidence"] = 0.0

        return chat_items
    except Exception as exc:
        logger.error("Failed to retrieve chat history: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve chat history."
        )

@router.get("/{document_id}/sources", response_model=DocumentSourcesResponse)
def get_document_sources(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Returns all available source metadata for a specific document.
    """
    supabase = get_supabase()
    try:
        doc_check = (
            supabase.table("documents")
            .select("id")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Error verifying document ownership for %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error verifying document access."
        ) from exc

    try:
        chunks_res = (
            supabase.table("document_chunks")
            .select("id, page_number, chunk_index")
            .eq("document_id", document_id)
            .order("chunk_index", desc=False)
            .execute()
        )
        sources = [
            {
                "chunk_id": str(c["id"]),
                "page_number": int(c["page_number"]),
                "chunk_index": int(c["chunk_index"])
            }
            for c in chunks_res.data
        ]
        return DocumentSourcesResponse(document_id=document_id, sources=sources)
    except Exception as exc:
        logger.error("Failed to retrieve document source metadata: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve document source metadata."
        )

@router.get("/{document_id}/chunk/{chunk_id}", response_model=ChunkDetailResponse)
def get_chunk_details(
    document_id: str,
    chunk_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Returns complete chunk information.
    """
    supabase = get_supabase()
    try:
        doc_check = (
            supabase.table("documents")
            .select("id")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Error verifying document ownership for %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error verifying document access."
        ) from exc

    try:
        chunk_res = (
            supabase.table("document_chunks")
            .select("id, page_number, chunk_index, chunk_text")
            .eq("id", chunk_id)
            .eq("document_id", document_id)
            .execute()
        )
        if not chunk_res.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chunk not found."
            )
        c = chunk_res.data[0]
        return ChunkDetailResponse(
            chunk_id=str(c["id"]),
            page_number=int(c["page_number"]),
            chunk_index=int(c["chunk_index"]),
            chunk_text=str(c["chunk_text"])
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to retrieve chunk details: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve chunk details."
        )

@router.post("/{document_id}/research-report", response_model=ResearchReportResponse)
def create_research_report(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Generate an Executive Summary, Key Findings, and Technical Insights.
    """
    # Verify ownership of document
    supabase = get_supabase()
    try:
        doc_check = (
            supabase.table("documents")
            .select("id")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Error verifying document ownership for %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error verifying document access."
        ) from exc

    # Check index status
    index_exists, metadata_exists = check_index_status(document_id)
    if not (index_exists and metadata_exists):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document is not indexed. Please index the document first."
        )

    try:
        result = generate_research_report(document_id, current_user["id"])
        return ResearchReportResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.error("Failed to generate research report: %s", exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error generating report.")

@router.post("/{document_id}/study-notes", response_model=StudyNotesResponse)
def create_study_notes(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Generate Quick Notes, Detailed Notes, and Revision Notes.
    """
    # Verify ownership of document
    supabase = get_supabase()
    try:
        doc_check = (
            supabase.table("documents")
            .select("id")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Error verifying document ownership for %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error verifying document access."
        ) from exc

    # Check index status
    index_exists, metadata_exists = check_index_status(document_id)
    if not (index_exists and metadata_exists):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document is not indexed. Please index the document first."
        )

    try:
        result = generate_study_notes(document_id, current_user["id"])
        return StudyNotesResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.error("Failed to generate study notes: %s", exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error generating notes.")

@router.post("/{document_id}/interview-questions", response_model=InterviewQuestionsResponse)
def create_interview_questions(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Generate Beginner, Intermediate, and Advanced questions.
    """
    # Verify ownership of document
    supabase = get_supabase()
    try:
        doc_check = (
            supabase.table("documents")
            .select("id")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Error verifying document ownership for %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error verifying document access."
        ) from exc

    # Check index status
    index_exists, metadata_exists = check_index_status(document_id)
    if not (index_exists and metadata_exists):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document is not indexed. Please index the document first."
        )

    try:
        result = generate_interview_questions(document_id, current_user["id"])
        return InterviewQuestionsResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.error("Failed to generate interview questions: %s", exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error generating questions.")

@router.get("/{document_id}/research-history")
def get_research_history(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Return previously generated reports and notes for the document.
    """
    supabase = get_supabase()
    # Verify ownership of document
    try:
        doc_check = (
            supabase.table("documents")
            .select("id")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Error verifying document ownership for %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error verifying document access."
        ) from exc

    try:
        reports_res = (
            supabase.table("research_reports")
            .select("*")
            .eq("document_id", document_id)
            .eq("user_id", current_user["id"])
            .order("created_at", desc=True)
            .execute()
        )
        notes_res = (
            supabase.table("study_notes")
            .select("*")
            .eq("document_id", document_id)
            .eq("user_id", current_user["id"])
            .order("created_at", desc=True)
            .execute()
        )
        return {
            "reports": reports_res.data or [],
            "notes": notes_res.data or []
        }
    except Exception as exc:
        logger.error("Failed to retrieve research history: %s", exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to retrieve history.")

@router.post("/multi-search", response_model=MultiSearchResponse)
def multi_search_documents(
    payload: MultiSearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Search across multiple documents, returning merged similarity search results.
    """
    try:
        matches = perform_multi_document_search(payload.document_ids, payload.query, current_user["id"])
        return MultiSearchResponse(matches=matches)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.error("Error performing multi-document search: %s", exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error.")

@router.post("/multi-ask", response_model=MultiAskResponse)
def multi_ask_documents(
    payload: MultiAskRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Ask a question across multiple documents.
    """
    try:
        result = perform_multi_document_ask(payload.document_ids, payload.question, current_user["id"])
        return MultiAskResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.error("Error performing multi-document ask: %s", exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error.")

@router.post("/compare", response_model=CompareResponse)
def compare_selected_documents(
    payload: CompareRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Compare multiple selected documents.
    """
    try:
        result = compare_documents(payload.document_ids, current_user["id"])
        return CompareResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.error("Error comparing documents: %s", exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error.")

@router.post("/multi-summary", response_model=MultiSummaryResponse)
def multi_summary_documents(
    payload: MultiSummaryRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Generate combined summary and insights for multiple documents.
    """
    try:
        result = generate_multi_document_summary(payload.document_ids, current_user["id"])
        return MultiSummaryResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.error("Error generating multi-summary: %s", exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error.")

def log_activity(user_id: str, activity_type: str, metadata: dict = None):
    try:
        supabase = get_supabase()
        supabase.table("activity_logs").insert({
            "user_id": user_id,
            "activity_type": activity_type,
            "metadata": metadata or {}
        }).execute()
    except Exception as exc:
        logger.error("Failed to log activity %s: %s", activity_type, exc)

from pydantic import BaseModel
class RenameRequest(BaseModel):
    file_name: str

@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Deletes document metadata, database chunks, original PDF, and index files.
    """
    supabase = get_supabase()
    try:
        # Check ownership and fetch document
        doc_res = (
            supabase.table("documents")
            .select("*")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_res.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )
        doc = doc_res.data[0]
        
        # Delete original PDF from disk
        file_path = doc.get("file_path")
        if file_path:
            abs_file_path = get_absolute_path(file_path)
            if os.path.exists(abs_file_path):
                try:
                    os.remove(abs_file_path)
                except Exception as e:
                    logger.error("Failed to delete original PDF file: %s", e)

        # Delete FAISS index files
        from app.services.faiss_service import FAISS_DIR
        index_path = os.path.join(FAISS_DIR, f"{document_id}.index")
        meta_path = os.path.join(FAISS_DIR, f"{document_id}_metadata.json")
        for path in [index_path, meta_path]:
            if os.path.exists(path):
                try:
                    os.remove(path)
                except Exception as e:
                    logger.error("Failed to delete FAISS file %s: %s", path, e)

        # Delete document from database (cascades chunks)
        supabase.table("documents").delete().eq("id", document_id).execute()
        
        log_activity(current_user["id"], "delete", {"document_id": document_id, "file_name": doc["file_name"]})
        
        return {"success": True, "message": "Document deleted successfully."}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to delete document %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete document."
        )

@router.patch("/{document_id}/rename")
def rename_document(
    document_id: str,
    payload: RenameRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Rename a specific document.
    """
    supabase = get_supabase()
    try:
        # Check ownership
        doc_check = (
            supabase.table("documents")
            .select("id")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )

        # Update file name
        supabase.table("documents").update({"file_name": payload.file_name}).eq("id", document_id).execute()
        
        log_activity(current_user["id"], "rename", {"document_id": document_id, "new_name": payload.file_name})
        
        return {"success": True, "message": "Document renamed successfully."}
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to rename document %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to rename document."
        )

@router.post("/{document_id}/reindex")
def reindex_document(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Rebuilds the FAISS index and metadata files for a specific document.
    """
    supabase = get_supabase()
    try:
        # Check ownership
        doc_check = (
            supabase.table("documents")
            .select("id")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )

        # Re-run index builder
        result = process_vector_indexing(document_id)
        
        log_activity(current_user["id"], "reindex", {"document_id": document_id})
        
        return {"success": True, "message": "Document re-indexed successfully.", "details": result}
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to re-index document %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to re-index document."
        )

@router.get("/{document_id}/download")
def download_original_pdf(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Download the original PDF file from the local file system.
    """
    supabase = get_supabase()
    try:
        doc_res = (
            supabase.table("documents")
            .select("*")
            .eq("id", document_id)
            .eq("user_id", current_user["id"])
            .execute()
        )
        if not doc_res.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied."
            )
        doc = doc_res.data[0]
        
        file_path = doc.get("file_path")
        abs_file_path = get_absolute_path(file_path) if file_path else ""
        if not abs_file_path or not os.path.exists(abs_file_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="PDF file not found on disk."
            )

        from fastapi.responses import FileResponse
        return FileResponse(
            path=abs_file_path,
            filename=doc["file_name"],
            media_type="application/pdf"
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to download PDF %s: %s", document_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to download original PDF."
        )






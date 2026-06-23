import os
import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse

from app.core.database import get_supabase
from app.core.security import get_current_user
from app.services.ppt_generator import generate_ppt_file
from app.services.report_generator import generate_report_file
from app.models.output import (
    GeneratePPTRequest,
    GenerateReportRequest,
    OutputActionResponse,
    OutputHistoryItem
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/outputs", tags=["outputs"])

def get_absolute_path(path: str) -> str:
    if not path:
        return ""
    if os.path.isabs(path):
        return path
    from app.core.config import BACKEND_DIR
    return os.path.join(str(BACKEND_DIR), path)

def verify_document_ownership(document_ids: List[str], user_id: str):
    supabase = get_supabase()
    try:
        res = (
            supabase.table("documents")
            .select("id")
            .in_("id", document_ids)
            .eq("user_id", user_id)
            .execute()
        )
        if len(res.data or []) != len(document_ids):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied. One or more documents do not belong to you or do not exist."
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to verify document ownership: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify document ownership."
        )

@router.post("/generate-ppt", response_model=OutputActionResponse)
def generate_ppt(
    payload: GeneratePPTRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Generate and save a PPTX presentation based on document analysis.
    """
    if not payload.document_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No documents selected."
        )

    # Enforce slide count limits
    if payload.slide_count < 1 or payload.slide_count > 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Slide count must be between 1 and 20."
        )

    # Verify ownership of all requested documents
    verify_document_ownership(payload.document_ids, current_user["id"])

    try:
        # Call service to build ppt
        result = generate_ppt_file(
            document_ids=payload.document_ids,
            title=payload.title,
            slide_count=payload.slide_count,
            user_id=current_user["id"]
        )

        supabase = get_supabase()
        relative_path = f"generated_outputs/{result['file_name']}"
        db_res = supabase.table("generated_outputs").insert({
            "user_id": current_user["id"],
            "document_ids": payload.document_ids,
            "output_type": "ppt",
            "file_name": result["file_name"],
            "file_path": relative_path
        }).execute()

        output_id = db_res.data[0]["id"] if db_res.data else ""

        return OutputActionResponse(
            message="PPT generated successfully",
            output_id=output_id,
            file_name=result["file_name"],
            download_url=f"/outputs/{output_id}/download"
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.exception("Failed to generate PPT presentation: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while generating presentation."
        )

@router.post("/generate-report", response_model=OutputActionResponse)
def generate_report(
    payload: GenerateReportRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Generate and save a PDF or DOCX research report.
    """
    fmt = payload.format.lower()
    if fmt not in ["pdf", "docx"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported format: {payload.format}. Only pdf and docx are supported."
        )

    if not payload.document_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No documents selected."
        )

    # Verify ownership of all requested documents
    verify_document_ownership(payload.document_ids, current_user["id"])

    try:
        result = generate_report_file(
            document_ids=payload.document_ids,
            title=payload.title,
            format_type=fmt,
            user_id=current_user["id"]
        )

        supabase = get_supabase()
        relative_path = f"generated_outputs/{result['file_name']}"
        db_res = supabase.table("generated_outputs").insert({
            "user_id": current_user["id"],
            "document_ids": payload.document_ids,
            "output_type": fmt,
            "file_name": result["file_name"],
            "file_path": relative_path
        }).execute()

        output_id = db_res.data[0]["id"] if db_res.data else ""

        return OutputActionResponse(
            message="Report generated successfully",
            output_id=output_id,
            file_name=result["file_name"],
            download_url=f"/outputs/{output_id}/download"
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.exception("Failed to generate research report: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while generating report."
        )

@router.get("", response_model=List[OutputHistoryItem])
def list_generated_outputs(
    current_user: dict = Depends(get_current_user)
):
    """
    Return all generated outputs for the logged-in user.
    """
    supabase = get_supabase()
    try:
        res = (
            supabase.table("generated_outputs")
            .select("*")
            .eq("user_id", current_user["id"])
            .order("created_at", desc=True)
            .execute()
        )
        return res.data or []
    except Exception as exc:
        logger.error("Failed to list generated outputs: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to load outputs history."
        )

@router.get("/{output_id}/download")
def download_output_file(
    output_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Download a previously generated output file.
    """
    supabase = get_supabase()
    try:
        res = (
            supabase.table("generated_outputs")
            .select("*")
            .eq("id", output_id)
            .execute()
        )
        if not res.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Output record not found."
            )
        
        record = res.data[0]
        # Check ownership
        if str(record["user_id"]) != str(current_user["id"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied."
            )

        file_path = record["file_path"]
        abs_file_path = get_absolute_path(file_path) if file_path else ""
        if not abs_file_path or not os.path.exists(abs_file_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found on disk."
            )

        return FileResponse(
            path=abs_file_path,
            filename=record["file_name"],
            media_type="application/octet-stream"
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed downloading generated file: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while downloading file."
        )

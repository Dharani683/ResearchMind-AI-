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

    try:
        # Call service to build ppt
        result = generate_ppt_file(
            document_ids=payload.document_ids,
            title=payload.title,
            slide_count=payload.slide_count,
            user_id=current_user["id"]
        )

        supabase = get_supabase()
        db_res = supabase.table("generated_outputs").insert({
            "user_id": current_user["id"],
            "document_ids": payload.document_ids,
            "output_type": "ppt",
            "file_name": result["file_name"],
            "file_path": result["file_path"]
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

    try:
        result = generate_report_file(
            document_ids=payload.document_ids,
            title=payload.title,
            format_type=fmt,
            user_id=current_user["id"]
        )

        supabase = get_supabase()
        db_res = supabase.table("generated_outputs").insert({
            "user_id": current_user["id"],
            "document_ids": payload.document_ids,
            "output_type": fmt,
            "file_name": result["file_name"],
            "file_path": result["file_path"]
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
        if not os.path.exists(file_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found on disk."
            )

        return FileResponse(
            path=file_path,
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

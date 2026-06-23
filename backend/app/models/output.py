from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class GeneratePPTRequest(BaseModel):
    document_ids: List[str]
    title: str
    slide_count: int

class GenerateReportRequest(BaseModel):
    document_ids: List[str]
    title: str
    format: str # 'pdf' or 'docx'

class OutputActionResponse(BaseModel):
    message: str
    output_id: str
    file_name: str
    download_url: str

class OutputHistoryItem(BaseModel):
    id: str
    user_id: str
    document_ids: List[str]
    output_type: str
    file_name: str
    file_path: str
    created_at: datetime

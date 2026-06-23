from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class DocumentResponse(BaseModel):
    id: str
    user_id: str
    file_name: str
    file_path: str
    file_size: Optional[int] = None
    content_type: Optional[str] = None
    status: str
    pages_processed: Optional[int] = 0
    chunks_created: Optional[int] = 0
    created_at: datetime

class DocumentUploadSummary(BaseModel):
    document_id: str
    pages_processed: int
    chunks_created: int
    status: str

class ChunkResponse(BaseModel):
    id: str
    document_id: str
    page_number: int
    chunk_index: int
    chunk_text: str
    created_at: datetime

class DocumentChunksResponse(BaseModel):
    document_id: str
    total_chunks: int
    chunks: List[ChunkResponse]

class DocumentIndexResponse(BaseModel):
    message: str
    document_id: str
    chunks_indexed: int
    index_path: str
    status: str

class DocumentIndexStatusResponse(BaseModel):
    document_id: str
    status: str
    index_exists: bool
    metadata_exists: bool

class AskRequest(BaseModel):
    question: str

class SourceResponse(BaseModel):
    page_number: int
    chunk_index: int
    score: float

class AskResponse(BaseModel):
    answer: str
    confidence: float
    sources: List[SourceResponse]

class SearchRequest(BaseModel):
    query: str

class SearchMatchResponse(BaseModel):
    chunk_text: str
    page_number: int
    score: float

class SearchResponse(BaseModel):
    matches: List[SearchMatchResponse]

class SourceMetadataResponse(BaseModel):
    chunk_id: str
    page_number: int
    chunk_index: int

class DocumentSourcesResponse(BaseModel):
    document_id: str
    sources: List[SourceMetadataResponse]

class ChunkDetailResponse(BaseModel):
    chunk_id: str
    page_number: int
    chunk_index: int
    chunk_text: str

class ResearchReportResponse(BaseModel):
    executive_summary: str
    key_findings: List[str]
    important_concepts: List[dict]
    technical_insights: List[str]
    action_items: List[str]
    sources: List[SourceResponse]
    confidence: float

class StudyNotesResponse(BaseModel):
    quick_notes: List[str]
    detailed_notes: List[str]
    revision_notes: List[str]
    sources: List[SourceResponse]
    confidence: float

class InterviewQuestionItem(BaseModel):
    question: str
    answer: str
    source: str

class InterviewQuestionsResponse(BaseModel):
    beginner: List[InterviewQuestionItem]
    intermediate: List[InterviewQuestionItem]
    advanced: List[InterviewQuestionItem]
    sources: List[SourceResponse]
    confidence: float

class MultiSearchRequest(BaseModel):
    document_ids: List[str]
    query: str

class MultiSearchMatch(BaseModel):
    document_id: str
    document_name: str
    page_number: int
    chunk_index: int
    score: float
    chunk_text: str

class MultiSearchResponse(BaseModel):
    matches: List[MultiSearchMatch]

class MultiAskRequest(BaseModel):
    document_ids: List[str]
    question: str

class MultiAskSource(BaseModel):
    document_id: str
    document_name: str
    page_number: int
    chunk_index: int
    score: float

class MultiAskResponse(BaseModel):
    answer: str
    confidence: float
    sources: List[MultiAskSource]

class CompareRequest(BaseModel):
    document_ids: List[str]

class CompareResponse(BaseModel):
    common_themes: List[str]
    differences: List[str]
    unique_points: List[str]
    summary: str
    sources: List[MultiAskSource]

class MultiSummaryRequest(BaseModel):
    document_ids: List[str]

class MultiSummaryResponse(BaseModel):
    combined_summary: str
    key_findings: List[str]
    technical_insights: List[str]
    sources: List[MultiAskSource]





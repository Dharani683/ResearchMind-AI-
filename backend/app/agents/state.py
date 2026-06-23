from typing import TypedDict, List, Dict, Any

class ResearchState(TypedDict):
    user_id: str
    query: str
    document_ids: List[str]
    retrieved_chunks: List[Dict[str, Any]]
    summary: str
    citations: List[Dict[str, Any]]
    notes: List[str]
    questions: List[Dict[str, Any]]
    report: str
    presentation: str
    final_response: str

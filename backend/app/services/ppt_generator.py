import os
import time
import logging
from pptx import Presentation
from pptx.util import Inches, Pt
from typing import List, Dict, Any
from app.core.database import get_supabase
from app.services.research_agent import generate_research_report
from app.services.comparison_service import compare_documents

logger = logging.getLogger(__name__)

OUTPUTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "generated_outputs"
)

def ensure_outputs_dir():
    os.makedirs(OUTPUTS_DIR, exist_ok=True)

def generate_ppt_file(document_ids: List[str], title: str, slide_count: int, user_id: str) -> Dict[str, Any]:
    """
    Generates a PowerPoint presentation using single or multi-document analysis content
    and saves the file locally in generated_outputs directory.
    """
    ensure_outputs_dir()
    prs = Presentation()
    
    # Fetch content to fill the slides
    is_multi = len(document_ids) > 1
    
    # 1. Fetch analysis data
    summary_text = ""
    findings = []
    concepts = []
    insights = []
    comparison_text = ""
    citations = []

    if is_multi:
        try:
            comp_res = compare_documents(document_ids, user_id)
            summary_text = comp_res.get("summary", "")
            findings = comp_res.get("common_themes", [])
            concepts = comp_res.get("unique_points", [])
            insights = comp_res.get("differences", [])
            comparison_text = "Analysis conducted across multiple uploaded documents side-by-side."
            citations = comp_res.get("sources", [])
        except Exception as exc:
            logger.error("Failed comparison for PPT generation: %s", exc)
            summary_text = "Multi-document comparative presentation."
    else:
        try:
            report_res = generate_research_report(document_ids[0], user_id)
            summary_text = report_res.get("executive_summary", "")
            findings = report_res.get("key_findings", [])
            concepts = report_res.get("important_concepts", [])
            insights = report_res.get("technical_insights", [])
            citations = report_res.get("sources", [])
        except Exception as exc:
            logger.error("Failed report for PPT generation: %s", exc)
            summary_text = "Single-document research presentation."

    # Helper function to add standard content slides
    def add_slide(prs, title_text: str, bullets: List[str] | str):
        blank_slide_layout = prs.slide_layouts[1] # Title and Content layout
        slide = prs.slides.add_slide(blank_slide_layout)
        
        # Set Title
        title_shape = slide.shapes.title
        title_shape.text = title_text
        
        # Set Body / Content
        body_shape = slide.placeholders[1]
        tf = body_shape.text_frame
        tf.word_wrap = True
        
        if isinstance(bullets, str):
            p = tf.add_paragraph()
            p.text = bullets
            p.font.size = Pt(18)
        else:
            for item in bullets[:6]: # Limit bullet counts per slide to fit layout
                p = tf.add_paragraph()
                p.text = str(item)
                p.font.size = Pt(16)
                p.level = 0

    # 1. Title Slide
    title_slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(title_slide_layout)
    slide.shapes.title.text = title
    slide.placeholders[1].text = f"ResearchMind AI generated presentation\nDocuments analyzed: {len(document_ids)}"

    # 2. Problem / Topic Overview
    overview_text = (
        f"This presentation synthesizes research outcomes and methodologies extracted from "
        f"{'multiple related files' if is_multi else 'the uploaded document'}.\n\n"
        f"Goal: Trace concepts, extract key insights, and attribute source citations."
    )
    add_slide(prs, "Topic Overview", overview_text)

    # 3. Document Summary
    # Truncate summary if too long for slide
    summary_trimmed = summary_text[:800] + "..." if len(summary_text) > 800 else summary_text
    add_slide(prs, "Executive Summary", summary_trimmed)

    # 4. Key Findings
    add_slide(prs, "Key Findings", findings if findings else ["No key findings available."])

    # 5. Important Concepts
    concept_bullets = []
    for c in concepts[:5]:
        if isinstance(c, dict):
            name = c.get("concept_name", "")
            exp = c.get("explanation", "")
            src = c.get("source", "")
            concept_bullets.append(f"{name}: {exp} ({src})")
        else:
            concept_bullets.append(str(c))
    add_slide(prs, "Important Concepts", concept_bullets if concept_bullets else ["No key concepts listed."])

    # 6. Technical Insights
    add_slide(prs, "Technical Insights", insights if insights else ["No technical insights listed."])

    # 7. Comparison Insights (if multiple documents)
    if is_multi:
        add_slide(prs, "Cross-Document Comparison", comparison_text)

    # 8. Sources / Citations
    citation_bullets = []
    for cit in citations[:6]:
        doc_name = cit.get("document_name", "Document")
        page = cit.get("page_number", 0)
        score = cit.get("score", 0.0)
        citation_bullets.append(f"{doc_name} (Page {page}) - Relevance Score: {(score * 100).toFixed(0) if hasattr(score, 'toFixed') else round(score * 100)}%")
    add_slide(prs, "Sources & References", citation_bullets if citation_bullets else ["No citation sources listed."])

    # 9. Conclusion
    add_slide(prs, "Conclusion", "Synthesized research analysis complete. The references and page-level source citations prove traceability of these findings.")

    # Save to local file
    timestamp = int(time.time())
    file_name = f"researchmind_ppt_{timestamp}.pptx"
    file_path = os.path.join(OUTPUTS_DIR, file_name)
    
    prs.save(file_path)

    return {
        "file_name": file_name,
        "file_path": file_path
    }

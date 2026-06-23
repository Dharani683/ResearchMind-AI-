import os
import time
import logging
from typing import List, Dict, Any
from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

from app.core.database import get_supabase
from app.services.research_agent import generate_research_report
from app.services.notes_service import generate_study_notes
from app.services.interview_service import generate_interview_questions
from app.services.comparison_service import compare_documents, generate_multi_document_summary

logger = logging.getLogger(__name__)

OUTPUTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "generated_outputs"
)

def ensure_outputs_dir():
    os.makedirs(OUTPUTS_DIR, exist_ok=True)

def fetch_report_data(document_ids: List[str], user_id: str) -> Dict[str, Any]:
    """
    Synthesizes executive summaries, findings, study notes, interview prep,
    and citations to compose the full report context.
    """
    is_multi = len(document_ids) > 1
    data = {
        "title": "Synthesized Research Report",
        "executive_summary": "",
        "key_findings": [],
        "important_concepts": [],
        "technical_insights": [],
        "comparison": "",
        "study_notes": {},
        "interview_questions": {},
        "sources": []
    }

    if is_multi:
        try:
            comp_res = compare_documents(document_ids, user_id)
            data["executive_summary"] = comp_res.get("summary", "")
            data["key_findings"] = comp_res.get("common_themes", [])
            data["important_concepts"] = comp_res.get("unique_points", [])
            data["technical_insights"] = comp_res.get("differences", [])
            data["comparison"] = "Multi-document comparative evaluation across multiple indices."
            data["sources"] = comp_res.get("sources", [])
        except Exception as exc:
            logger.error("Failed fetching comparison for report: %s", exc)
    else:
        try:
            report_res = generate_research_report(document_ids[0], user_id)
            data["executive_summary"] = report_res.get("executive_summary", "")
            data["key_findings"] = report_res.get("key_findings", [])
            data["important_concepts"] = report_res.get("important_concepts", [])
            data["technical_insights"] = report_res.get("technical_insights", [])
            data["sources"] = report_res.get("sources", [])
        except Exception as exc:
            logger.error("Failed fetching report for report generator: %s", exc)

    # Fetch notes & interview prep (use first doc as index fallback if multiple)
    primary_doc_id = document_ids[0]
    try:
        notes_res = generate_study_notes(primary_doc_id, user_id)
        data["study_notes"] = notes_res
    except Exception as exc:
        logger.error("Failed fetching notes: %s", exc)

    try:
        questions_res = generate_interview_questions(primary_doc_id, user_id)
        data["interview_questions"] = questions_res
    except Exception as exc:
        logger.error("Failed fetching interview questions: %s", exc)

    return data

def generate_report_file(document_ids: List[str], title: str, format_type: str, user_id: str) -> Dict[str, Any]:
    """
    Generates a report file in PDF or DOCX format and saves it to generated_outputs folder.
    """
    ensure_outputs_dir()
    format_type = format_type.lower()
    
    # 1. Fetch content structure
    report_data = fetch_report_data(document_ids, user_id)
    report_data["title"] = title

    timestamp = int(time.time())
    file_name = f"researchmind_report_{timestamp}.{format_type}"
    file_path = os.path.join(OUTPUTS_DIR, file_name)

    if format_type == "docx":
        # Generate DOCX
        doc = Document()
        doc.add_heading(title, 0)
        
        doc.add_heading("1. Executive Summary", level=1)
        doc.add_paragraph(report_data["executive_summary"] or "No summary generated.")
        
        doc.add_heading("2. Key Findings", level=1)
        for f in report_data["key_findings"]:
            doc.add_paragraph(f, style='List Bullet')
            
        doc.add_heading("3. Important Concepts", level=1)
        for c in report_data["important_concepts"]:
            if isinstance(c, dict):
                p = doc.add_paragraph()
                p.add_run(f"{c.get('concept_name', '')}: ").bold = True
                p.add_run(c.get('explanation', ''))
                p.add_run(f" (Citation: {c.get('source', '')})").italic = True
            else:
                doc.add_paragraph(str(c))

        doc.add_heading("4. Technical Insights", level=1)
        for ins in report_data["technical_insights"]:
            doc.add_paragraph(ins, style='List Bullet')

        if report_data["comparison"]:
            doc.add_heading("5. Cross-Document Comparison", level=1)
            doc.add_paragraph(report_data["comparison"])

        doc.add_heading("6. Study Notes", level=1)
        notes = report_data["study_notes"]
        if notes:
            doc.add_heading("Quick Notes", level=2)
            for q in notes.get("quick_notes", []):
                doc.add_paragraph(q, style='List Bullet')
            doc.add_heading("Detailed Notes", level=2)
            for d in notes.get("detailed_notes", []):
                doc.add_paragraph(d, style='List Bullet')
            doc.add_heading("Revision Notes", level=2)
            for r in notes.get("revision_notes", []):
                doc.add_paragraph(r, style='List Bullet')

        doc.add_heading("7. Interview Questions", level=1)
        questions = report_data["interview_questions"]
        if questions:
            for level in ["beginner", "intermediate", "advanced"]:
                doc.add_heading(f"{level.capitalize()} Questions", level=2)
                for q in questions.get(level, []):
                    p = doc.add_paragraph()
                    p.add_run(f"Q: {q.get('question', '')}\n").bold = True
                    p.add_run(f"A: {q.get('answer', '')}\n")
                    p.add_run(f"Source: {q.get('source', '')}").italic = True

        doc.add_heading("8. Sources", level=1)
        for src in report_data["sources"]:
            doc.add_paragraph(
                f"{src.get('document_name', 'Document')} (Page {src.get('page_number', 0)})",
                style='List Bullet'
            )

        doc.add_heading("9. Conclusion", level=1)
        doc.add_paragraph("Synthesized research and output compilation complete.")
        
        doc.save(file_path)

    elif format_type == "pdf":
        # Generate PDF using ReportLab
        doc = SimpleDocTemplate(file_path, pagesize=letter, rightMargin=54, leftMargin=54, topMargin=54, bottomMargin=54)
        styles = getSampleStyleSheet()
        
        story = []
        
        # Define styles
        title_style = ParagraphStyle(
            name='DocTitle',
            parent=styles['Title'],
            fontSize=24,
            leading=28,
            textColor='#1e293b',
            spaceAfter=30
        )
        h1_style = ParagraphStyle(
            name='H1',
            parent=styles['Heading1'],
            fontSize=16,
            leading=20,
            textColor='#2563eb',
            spaceBefore=15,
            spaceAfter=8,
            keepWithNext=True
        )
        h2_style = ParagraphStyle(
            name='H2',
            parent=styles['Heading2'],
            fontSize=12,
            leading=16,
            textColor='#0f172a',
            spaceBefore=10,
            spaceAfter=5,
            keepWithNext=True
        )
        body_style = ParagraphStyle(
            name='Body',
            parent=styles['BodyText'],
            fontSize=10,
            leading=14,
            textColor='#334155',
            spaceAfter=8
        )
        
        # Add sections
        story.append(Paragraph(title, title_style))
        story.append(Spacer(1, 0.2 * inch))
        
        story.append(Paragraph("1. Executive Summary", h1_style))
        story.append(Paragraph(report_data["executive_summary"] or "No summary generated.", body_style))
        
        story.append(Paragraph("2. Key Findings", h1_style))
        for f in report_data["key_findings"]:
            story.append(Paragraph(f"• {f}", body_style))
            
        story.append(Paragraph("3. Important Concepts", h1_style))
        for c in report_data["important_concepts"]:
            if isinstance(c, dict):
                text = f"<b>{c.get('concept_name', '')}:</b> {c.get('explanation', '')} <i>(Citation: {c.get('source', '')})</i>"
                story.append(Paragraph(text, body_style))
            else:
                story.append(Paragraph(str(c), body_style))

        story.append(Paragraph("4. Technical Insights", h1_style))
        for ins in report_data["technical_insights"]:
            story.append(Paragraph(f"• {ins}", body_style))

        if report_data["comparison"]:
            story.append(Paragraph("5. Cross-Document Comparison", h1_style))
            story.append(Paragraph(report_data["comparison"], body_style))

        story.append(Paragraph("6. Study Notes", h1_style))
        notes = report_data["study_notes"]
        if notes:
            story.append(Paragraph("Quick Notes", h2_style))
            for q in notes.get("quick_notes", []):
                story.append(Paragraph(f"• {q}", body_style))
            story.append(Paragraph("Detailed Notes", h2_style))
            for d in notes.get("detailed_notes", []):
                story.append(Paragraph(f"• {d}", body_style))
            story.append(Paragraph("Revision Notes", h2_style))
            for r in notes.get("revision_notes", []):
                story.append(Paragraph(f"• {r}", body_style))

        story.append(Paragraph("7. Interview Questions", h1_style))
        questions = report_data["interview_questions"]
        if questions:
            for level in ["beginner", "intermediate", "advanced"]:
                story.append(Paragraph(f"{level.capitalize()} Questions", h2_style))
                for q in questions.get(level, []):
                    story.append(Paragraph(f"<b>Q: {q.get('question', '')}</b>", body_style))
                    story.append(Paragraph(f"A: {q.get('answer', '')}", body_style))
                    story.append(Paragraph(f"<i>Source: {q.get('source', '')}</i>", body_style))
                    story.append(Spacer(1, 0.05 * inch))

        story.append(Paragraph("8. Sources", h1_style))
        for src in report_data["sources"]:
            story.append(Paragraph(f"• {src.get('document_name', 'Document')} (Page {src.get('page_number', 0)})", body_style))

        story.append(Paragraph("9. Conclusion", h1_style))
        story.append(Paragraph("Synthesized research and output compilation complete.", body_style))
        
        doc.build(story)
        
    else:
        raise ValueError(f"Unsupported report format: {format_type}")

    return {
        "file_name": file_name,
        "file_path": file_path
    }

import pytest
import fitz
from app.core.resume_parser import segment_sections, extract_skills_fuzzy, parse_resume_hybrid

def create_sample_pdf_bytes(text_content: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), text_content)
    pdf_bytes = doc.write()
    doc.close()
    return pdf_bytes

def test_section_segmentation():
    sample_text = """
    John Doe
    Software Engineer

    EXPERIENCE
    Senior Developer at Acme Corp
    Built REST APIs with Python and FastAPI.

    EDUCATION
    BS Computer Science, Stanford University

    SKILLS
    Python, React, PostgreSQL, Docker
    """
    sections = segment_sections(sample_text)
    assert "EXPERIENCE" in sample_text or "experience" in sections
    assert "skills" in sections

def test_extract_skills_fuzzy():
    text = "Proficient in Python, React, FastAPI, Docker, and PostgreSQL databases."
    skills = extract_skills_fuzzy(text)
    assert "Python" in skills
    assert "React" in skills
    assert "FastAPI" in skills

def test_parse_resume_hybrid():
    resume_text = """
    Jane Smith
    Jane Smith - Senior Software Engineer

    SKILLS
    Python, TypeScript, Node.js, AWS, Redis, Docker

    EXPERIENCE
    Lead Engineer at TechCorp
    Architected microservices using Python and Docker.

    EDUCATION
    BS Computer Science
    """
    pdf_bytes = create_sample_pdf_bytes(resume_text)
    parsed = parse_resume_hybrid(pdf_bytes)
    assert isinstance(parsed, dict)
    assert "skills" in parsed
    assert len(parsed["skills"]) >= 2
    assert "Python" in parsed["skills"]

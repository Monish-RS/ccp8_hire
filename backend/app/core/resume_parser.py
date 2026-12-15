import re
import json
import os
import logging
import pymupdf as fitz
from typing import Dict, Any, List
from rapidfuzz import process, fuzz
from app.core.llm_provider import get_llm_provider

logger = logging.getLogger("hiresense.resume_parser")

# Load taxonomy
TAXONOMY_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "skills_taxonomy.json")

def load_all_taxonomy_skills() -> List[str]:
    skills = []
    if os.path.exists(TAXONOMY_PATH):
        with open(TAXONOMY_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            for cat, skill_list in data.get("categories", {}).items():
                skills.extend(skill_list)
    return list(set(skills))

ALL_TAXONOMY_SKILLS = load_all_taxonomy_skills()


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract raw text from PDF bytes using PyMuPDF."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    text_blocks = []
    for page in doc:
        text_blocks.append(page.get_text())
    return "\n".join(text_blocks)


def segment_sections(text: str) -> Dict[str, str]:
    """Rule-based section segmentation using regex headers."""
    sections = {
        "header": "",
        "skills": "",
        "experience": "",
        "education": "",
        "projects": "",
        "other": ""
    }
    
    # Header patterns
    patterns = {
        "skills": r"(?i)\b(skills|technical skills|technologies|core competencies)\b",
        "experience": r"(?i)\b(experience|work experience|employment history|work history)\b",
        "education": r"(?i)\b(education|academic background|qualifications)\b",
        "projects": r"(?i)\b(projects|key projects|personal projects)\b"
    }

    lines = text.split("\n")
    current_section = "header"
    
    for line in lines:
        clean_line = line.strip()
        if not clean_line:
            continue
        
        matched_new_section = False
        for sec, pattern in patterns.items():
            if re.search(pattern, clean_line) and len(clean_line) < 40:
                current_section = sec
                matched_new_section = True
                break
        
        if not matched_new_section:
            sections[current_section] += line + "\n"

    return sections


def extract_entities_spacy_or_fallback(text: str) -> Dict[str, List[str]]:
    """Extract entities (ORG, DATE, PERSON) with spaCy or regex fallback."""
    entities = {"organizations": [], "dates": [], "persons": []}
    
    try:
        import spacy
        try:
            nlp = spacy.load("en_core_web_sm")
            doc = nlp(text)
            for ent in doc.ents:
                if ent.label_ == "ORG":
                    entities["organizations"].append(ent.text)
                elif ent.label_ in ("DATE", "TIME"):
                    entities["dates"].append(ent.text)
                elif ent.label_ == "PERSON":
                    entities["persons"].append(ent.text)
            logger.info("[ML Path Used]: spaCy NER model en_core_web_sm")
            return entities
        except Exception as e:
            logger.warning("spaCy model load failed: %s. Using Regex NER fallback.", str(e))
    except ImportError:
        logger.warning("spaCy package not available. Using Regex NER fallback.")

    # Fallback path: Regex-based entity extraction
    logger.info("[Fallback Path Used]: Regex Entity Extractor")
    date_pattern = r"\b(19\d{2}|20\d{2}|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b"
    org_pattern = r"\b[A-Z][a-zA-Z0-9\&\s]{2,20}(?:Inc|LLC|Corp|Technologies|Systems|University|College)\b"
    
    entities["dates"] = list(set(re.findall(date_pattern, text)))
    entities["organizations"] = list(set(re.findall(org_pattern, text)))
    return entities


def extract_skills_fuzzy(text: str, score_threshold: int = 80) -> List[str]:
    """Tokenize and fuzzy match text tokens against skills taxonomy."""
    if not ALL_TAXONOMY_SKILLS:
        return []
    
    found_skills = set()

    # Exact token / phrase check first
    for skill in ALL_TAXONOMY_SKILLS:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, text, re.IGNORECASE):
            found_skills.add(skill)

    # Rapidfuzz check on n-grams / words
    words = [w.strip(".,():;") for w in text.split() if len(w) >= 3]
    for word in set(words):
        matches = process.extract(word, ALL_TAXONOMY_SKILLS, scorer=fuzz.token_sort_ratio, limit=1)
        if matches:
            best_match, score, _ = matches[0]
            if score >= score_threshold:
                found_skills.add(best_match)

    return sorted(list(found_skills))


def parse_resume_hybrid(pdf_bytes: bytes) -> Dict[str, Any]:
    """
    Algorithm 1 Full Hybrid Resume Parser Pipeline:
    1. PyMuPDF raw text extraction
    2. Section segmentation
    3. spaCy NER / regex entity extraction
    4. Rapidfuzz taxonomy skill matching
    5. Fallback LLM enrichment for leftover unstructured data
    """
    raw_text = extract_text_from_pdf(pdf_bytes)
    sections = segment_sections(raw_text)
    entities = extract_entities_spacy_or_fallback(raw_text)
    skills = extract_skills_fuzzy(raw_text)

    # Name extraction from header or entity
    candidate_name = "Candidate"
    if entities["persons"]:
        candidate_name = entities["persons"][0]
    else:
        first_line = raw_text.strip().split("\n")[0]
        if len(first_line.split()) <= 4 and re.match(r"^[A-Za-z\s]+$", first_line):
            candidate_name = first_line.strip()

    # Experience section parsing
    exp_text = sections.get("experience", "")
    exp_list = []
    if exp_text:
        exp_lines = [l.strip() for l in exp_text.split("\n") if l.strip()]
        if exp_lines:
            exp_list.append({
                "title": exp_lines[0],
                "company": entities["organizations"][0] if entities["organizations"] else "Tech Corp",
                "details": exp_lines[1:5]
            })

    # Education section parsing
    edu_text = sections.get("education", "")
    edu_list = []
    if edu_text:
        edu_lines = [l.strip() for l in edu_text.split("\n") if l.strip()]
        if edu_lines:
            edu_list.append({
                "degree": edu_lines[0],
                "institution": entities["organizations"][-1] if len(entities["organizations"]) > 1 else "University",
            })

    # Projects parsing
    proj_text = sections.get("projects", "")
    proj_list = []
    if proj_text:
        proj_lines = [l.strip() for l in proj_text.split("\n") if l.strip()]
        if proj_lines:
            proj_list.append({
                "name": proj_lines[0],
                "description": " ".join(proj_lines[1:3]),
                "technologies": [s for s in skills if s.lower() in proj_text.lower()]
            })

    # LLM fallback enrichment on unclassified/leftover text
    if not skills or len(skills) < 3:
        logger.info("[LLM Fallback Used]: Calling LLM to enrich extracted skills")
        llm = get_llm_provider()
        prompt = f"Extract a JSON list of key technical skills from this resume snippet: {raw_text[:1000]}"
        try:
            llm_res = llm.generate_completion(prompt, json_mode=True)
            enriched = json.loads(llm_res)
            if isinstance(enriched, dict) and "skills" in enriched:
                skills = list(set(skills + enriched["skills"]))
        except Exception:
            pass

    return {
        "name": candidate_name,
        "skills": skills,
        "experience": exp_list,
        "education": edu_list,
        "projects": proj_list,
        "unstructured_text": sections.get("other", "")
    }

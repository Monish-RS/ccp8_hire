import logging
import re
import numpy as np
from typing import List, Dict, Any, Tuple
from app.core.resume_parser import ALL_TAXONOMY_SKILLS

logger = logging.getLogger("hiresense.skill_matcher")

def compute_cosine_similarity(vec1: np.ndarray, vec2: np.ndarray) -> float:
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return float(np.dot(vec1, vec2) / (norm1 * norm2))


def get_embeddings_sentence_transformers(text_list: List[str]) -> Tuple[np.ndarray, bool]:
    """Embed texts using sentence-transformers all-MiniLM-L6-v2."""
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2")
        embeddings = model.encode(text_list, convert_to_numpy=True)
        logger.info("[ML Path Used]: sentence-transformers (all-MiniLM-L6-v2)")
        return embeddings, True
    except Exception as e:
        logger.warning("sentence-transformers load/encode failed: %s. Using TF-IDF fallback.", str(e))
        return np.array([]), False


def get_embeddings_tfidf(text_list: List[str]) -> np.ndarray:
    """Fallback TF-IDF vectorizer embeddings."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    logger.info("[Fallback Path Used]: TF-IDF Vectorizer (scikit-learn)")
    vectorizer = TfidfVectorizer(stop_words="english")
    embeddings = vectorizer.fit_transform(text_list).toarray()
    return embeddings


def calculate_match_score(candidate_skills: List[str], job_description: str) -> Dict[str, Any]:
    """
    Algorithm 2 — Resume-to-Role Match Score with Gap Analysis
    """
    if not candidate_skills:
        return {
            "match_score": 0.0,
            "matched_skills": [],
            "missing_skills": [],
            "partial_matches": [],
            "cluster_scores": {},
            "fallback_used": "none"
        }

    # Whole-token match so short skills (R, SQL, Go) are not found inside longer words.
    jd_skills = []
    jd_text = job_description.lower()
    for skill in ALL_TAXONOMY_SKILLS:
        pattern = r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])"
        if re.search(pattern, jd_text):
            jd_skills.append(skill)

    if not jd_skills:
        # Fallback JD skills if none detected directly
        jd_skills = ["Python", "SQL", "Communication"]

    all_texts = candidate_skills + jd_skills + [job_description]
    embeddings, success = get_embeddings_sentence_transformers(all_texts)
    fallback_used = "sentence-transformers"

    if not success or embeddings.size == 0:
        embeddings = get_embeddings_tfidf(all_texts)
        fallback_used = "tfidf"

    n_cand = len(candidate_skills)
    n_jd = len(jd_skills)
    
    cand_embeds = embeddings[:n_cand]
    jd_embeds = embeddings[n_cand:n_cand + n_jd]
    jd_doc_embed = embeddings[-1]

    matched_skills = []
    partial_matches = []
    missing_skills = []
    sim_matrix = np.zeros((n_cand, n_jd))

    for i in range(n_cand):
        for j in range(n_jd):
            sim_matrix[i, j] = compute_cosine_similarity(cand_embeds[i], jd_embeds[j])

    # Analyze matches for each JD skill
    for j, jd_skill in enumerate(jd_skills):
        best_cand_idx = int(np.argmax(sim_matrix[:, j])) if n_cand > 0 else -1
        best_sim = float(sim_matrix[best_cand_idx, j]) if best_cand_idx >= 0 else 0.0

        if best_sim >= 0.80 or candidate_skills[best_cand_idx].lower() == jd_skill.lower():
            matched_skills.append(jd_skill)
        elif 0.50 <= best_sim < 0.80:
            partial_matches.append({
                "candidate_skill": candidate_skills[best_cand_idx],
                "required_skill": jd_skill,
                "similarity": round(best_sim, 2)
            })
        else:
            missing_skills.append(jd_skill)

    # Compute cluster level scores
    matched_skills = list(set(matched_skills))
    missing_skills = list(set(missing_skills))
    
    overall_match = (len(matched_skills) + 0.5 * len(partial_matches)) / max(len(jd_skills), 1)
    match_score = round(min(100.0, max(0.0, overall_match * 100.0)), 1)

    cluster_scores = {
        "technical_alignment": round(min(100.0, (len(matched_skills) / max(len(jd_skills), 1)) * 100), 1),
        "gap_severity": round(100.0 - (len(missing_skills) / max(len(jd_skills), 1)) * 100, 1)
    }

    return {
        "match_score": match_score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "partial_matches": partial_matches,
        "cluster_scores": cluster_scores,
        "fallback_used": fallback_used
    }

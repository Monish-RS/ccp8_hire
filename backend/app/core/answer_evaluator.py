import logging
import numpy as np
from typing import Dict, Any, List
from app.core.skill_matcher import get_embeddings_sentence_transformers, get_embeddings_tfidf, compute_cosine_similarity
from app.core.llm_provider import get_llm_provider

logger = logging.getLogger("hiresense.answer_evaluator")

def compute_semantic_score(candidate_answer: str, reference_answer: str) -> Dict[str, Any]:
    """1. Semantic Similarity Score via sentence-transformers or TF-IDF fallback."""
    texts = [candidate_answer, reference_answer]
    embeddings, success = get_embeddings_sentence_transformers(texts)
    fallback_used = "sentence-transformers"
    
    if not success or embeddings.size == 0:
        embeddings = get_embeddings_tfidf(texts)
        fallback_used = "tfidf"

    sim = compute_cosine_similarity(embeddings[0], embeddings[1])
    sim_score = max(0.0, min(1.0, float(sim)))
    
    return {
        "score": round(sim_score, 3),
        "fallback_used": fallback_used
    }


def extract_concepts_keybert_or_fallback(reference_answer: str) -> List[str]:
    """Extract key concepts from reference answer using KeyBERT or fallback."""
    try:
        from keybert import KeyBERT
        kw_model = KeyBERT()
        keywords = kw_model.extract_keywords(reference_answer, keyphrase_ngram_range=(1, 2), stop_words="english", top_n=5)
        concepts = [kw[0] for kw in keywords]
        logger.info("[ML Path Used]: KeyBERT concept extraction")
        return concepts
    except Exception as e:
        logger.warning("KeyBERT extraction failed: %s. Using TF-IDF/Regex keyphrase fallback.", str(e))

    # Fallback keyphrase extraction
    logger.info("[Fallback Path Used]: Regex/TF-IDF Keyphrase Extractor")
    words = [w.lower().strip(".,():;") for w in reference_answer.split() if len(w) > 4]
    stop_words = {"about", "there", "their", "which", "would", "should", "could", "using", "under"}
    filtered = [w for w in words if w not in stop_words]
    return list(set(filtered))[:5]


def compute_keyword_score(candidate_answer: str, reference_answer: str, required_concepts: List[str] = None) -> Dict[str, Any]:
    """2. Keyword & Key Concept Coverage Score."""
    if not required_concepts:
        required_concepts = extract_concepts_keybert_or_fallback(reference_answer)
    
    cand_lower = candidate_answer.lower()
    concepts_identified = []
    missing_concepts = []

    for concept in required_concepts:
        pattern = r"\b" + concept.lower() + r"\b"
        import re
        if re.search(pattern, cand_lower) or concept.lower() in cand_lower:
            concepts_identified.append(concept)
        else:
            missing_concepts.append(concept)

    if not required_concepts:
        score = 1.0
    else:
        score = len(concepts_identified) / len(required_concepts)

    return {
        "score": round(score, 3),
        "concepts_identified": concepts_identified,
        "missing_concepts": missing_concepts,
        "required_concepts": required_concepts
    }


def evaluate_answer_hybrid(
    question_text: str,
    reference_answer: str,
    candidate_answer: str,
    required_concepts: List[str] = None
) -> Dict[str, Any]:
    """
    Algorithm 4 — Hybrid Answer Evaluation (Explainable)
    final_score = 0.4*semantic_score + 0.3*keyword_score + 0.3*(rubric_score/10)
    """
    # 1. Semantic score
    sem_res = compute_semantic_score(candidate_answer, reference_answer)
    semantic_score = sem_res["score"]

    # 2. Keyword score
    kw_res = compute_keyword_score(candidate_answer, reference_answer, required_concepts)
    keyword_score = kw_res["score"]

    # 3. LLM Rubric evaluation
    llm = get_llm_provider()
    rubric_eval = llm.evaluate_rubric(question_text, reference_answer, candidate_answer)
    
    clarity = float(rubric_eval.get("clarity", 7.0))
    correctness = float(rubric_eval.get("correctness", 7.0))
    completeness = float(rubric_eval.get("completeness", 7.0))
    
    rubric_avg_10 = (clarity + correctness + completeness) / 3.0
    rubric_score_normalized = rubric_avg_10 / 10.0  # scale to 0-1

    # Final weighted score
    final_score = (0.4 * semantic_score) + (0.3 * keyword_score) + (0.3 * rubric_score_normalized)
    final_score = round(max(0.0, min(1.0, final_score)), 3)

    return {
        "final_score": final_score,
        "semantic_score": semantic_score,
        "keyword_score": keyword_score,
        "rubric_score": round(rubric_avg_10, 1),
        "rubric_breakdown": {
            "clarity": clarity,
            "correctness": correctness,
            "completeness": completeness
        },
        "concepts_identified": kw_res["concepts_identified"],
        "missing_concepts": kw_res["missing_concepts"],
        "feedback": {
            "strengths": rubric_eval.get("strengths", ["Clear explanation."]),
            "gaps": rubric_eval.get("gaps", ["Could elaborate on missing concepts."]),
            "suggested_next_step": rubric_eval.get("suggested_next_step", "Review reference material."),
            "rubric_breakdown": {
                "clarity": clarity,
                "correctness": correctness,
                "completeness": completeness
            },
            "concepts_identified": kw_res["concepts_identified"],
            "missing_concepts": kw_res["missing_concepts"]
        }
    }

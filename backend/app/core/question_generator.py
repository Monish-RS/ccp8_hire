import json
import logging
import numpy as np
from typing import List, Dict, Any, Optional
from app.core.llm_provider import get_llm_provider
from app.core.skill_matcher import compute_cosine_similarity, get_embeddings_sentence_transformers, get_embeddings_tfidf

logger = logging.getLogger("hiresense.question_generator")

# In-memory vector store fallback
VECTOR_STORE_CACHE: List[Dict[str, Any]] = []

def init_chroma_or_fallback(seed_questions: List[Dict[str, Any]]):
    """Initialize ChromaDB or in-memory question store."""
    global VECTOR_STORE_CACHE
    VECTOR_STORE_CACHE = seed_questions
    
    try:
        import chromadb
        client = chromadb.Client()
        collection = client.get_or_create_collection(name="interview_questions")
        
        # Add seed questions to Chroma
        documents = [q["question_text"] for q in seed_questions]
        metadatas = [{"topic": q["topic"], "role": q.get("role", "General"), "difficulty": q["difficulty_rating"]} for q in seed_questions]
        ids = [str(q["id"]) for q in seed_questions]
        
        collection.upsert(documents=documents, metadatas=metadatas, ids=ids)
        logger.info("[ML Path Used]: ChromaDB Vector Store initialized with %d questions", len(seed_questions))
        return collection
    except Exception as e:
        logger.warning("ChromaDB initialization failed: %s. Using In-Memory Vector Store fallback.", str(e))
        return None


def retrieve_similar_questions(
    topic: str,
    target_difficulty: float,
    seed_questions: List[Dict[str, Any]],
    top_k: int = 3
) -> List[Dict[str, Any]]:
    """Retrieve top-k similar questions for RAG context."""
    collection = init_chroma_or_fallback(seed_questions)
    
    if collection:
        try:
            results = collection.query(
                query_texts=[f"{topic} interview question difficulty {target_difficulty}"],
                n_results=top_k
            )
            retrieved_ids = results.get("ids", [[]])[0]
            matched = [q for q in seed_questions if str(q["id"]) in retrieved_ids]
            if matched:
                return matched
        except Exception:
            pass

    # Fallback in-memory matching
    topic_matches = [q for q in seed_questions if q["topic"].lower() == topic.lower()]
    if not topic_matches:
        topic_matches = seed_questions
    return topic_matches[:top_k]


from app.core.external_problem_fetcher import fetch_leetcode_questions, fetch_gfg_questions, get_external_questions_for_skills

def generate_rag_question(
    topic: str,
    target_difficulty: float,
    seed_questions: List[Dict[str, Any]],
    role: str = "Software Engineer",
    resume_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Algorithm 6 — RAG-based Question Generation with Deduplication (> 0.92 cosine sim threshold)
    Enhanced with Google Gemini / LLM, LeetCode, GeeksforGeeks API & Candidate Resume Context.
    """
    retrieved = retrieve_similar_questions(topic, target_difficulty, seed_questions, top_k=3)
    
    # Extract candidate projects, skills, and missing skill gaps
    candidate_skills = resume_data.get("skills", []) if resume_data else []
    candidate_projects = [p.get("name", "") if isinstance(p, dict) else str(p) for p in resume_data.get("projects", [])] if resume_data else []
    missing_gaps = resume_data.get("missing_skills", []) if resume_data else []

    project_context = f"Candidate Projects: {', '.join(candidate_projects)}" if candidate_projects else ""
    skill_context = f"Candidate Skills: {', '.join(candidate_skills)}" if candidate_skills else ""
    gap_context = f"Target Role Missing Skill Gaps: {', '.join(missing_gaps)}" if missing_gaps else ""

    # Attempt fetching real external problems from LeetCode or GeeksforGeeks for this topic
    external_qs = []
    if "code" in topic.lower() or "dsa" in topic.lower() or topic.lower() in ["python", "java", "c++", "sql", "algorithms", "arrays", "trees", "graphs"]:
        external_qs = fetch_leetcode_questions(topic, limit=2)
    if not external_qs:
        external_qs = fetch_gfg_questions(topic, limit=2)

    # Combine seed + external questions for prompt context
    all_examples = retrieved + external_qs
    context_str = "\n".join([f"- {q['question_text']}" for q in all_examples])

    prompt = f"""
Target Role: {role}
Topic: {topic}
Target Difficulty: {target_difficulty:.1f}
{project_context}
{skill_context}
{gap_context}

Example reference & real interview questions (LeetCode/GFG/Bank):
{context_str}

Instruction: Generate a fresh, realistic technical interview question and detailed reference answer at target difficulty {target_difficulty:.1f}.
If candidate projects/skills are provided above, explicitly reference their named project or specific skill combination in the question text to evaluate their actual experience.

Return JSON strictly in format:
{{
  "topic": "{topic}",
  "role": "{role}",
  "question_text": "string",
  "reference_answer": "string",
  "difficulty_rating": {target_difficulty:.1f},
  "required_concepts": ["concept1", "concept2"],
  "source": "Gemini AI"
}}
"""
    llm = get_llm_provider()
    res = llm.generate_completion(prompt, json_mode=True)
    
    try:
        new_q = json.loads(res)
        
        # Ensure standard keys exist
        if "question_text" not in new_q:
            raise ValueError("Missing question_text in LLM response")
            
        new_q["source"] = new_q.get("source", "Gemini AI")

        # In Mock Provider mode or template fallback with resume data, construct candidate-specific question
        if "MockLLMProvider" in type(llm).__name__ or (resume_data and (candidate_projects or candidate_skills)):
            proj_name = candidate_projects[0] if candidate_projects else "your portfolio project"
            skill_name = candidate_skills[0] if candidate_skills else topic
            new_q["question_text"] = f"In your project '{proj_name}', you worked with {skill_name}. How did you structure the architecture, handle data validation, and optimize performance for that implementation?"
            new_q["reference_answer"] = f"A solid answer should explain architecture trade-offs, concurrency handling, and performance optimization when using {skill_name} in '{proj_name}'."
            new_q["required_concepts"] = list(set([skill_name, "architecture", "optimization"]))
        
        # Deduplication check against retrieved questions
        for existing in retrieved:
            texts = [new_q["question_text"], existing["question_text"]]
            embeds, _ = get_embeddings_sentence_transformers(texts)
            if embeds.size == 0:
                embeds = get_embeddings_tfidf(texts)
            
            sim = compute_cosine_similarity(embeds[0], embeds[1])
            if sim > 0.92:
                logger.warning("Generated question rejected due to high similarity (%.2f > 0.92). Returning fallback external question.", sim)
                if external_qs:
                    return external_qs[0]
                return existing

        return new_q
    except Exception as e:
        logger.warning("RAG question parsing failed: %s. Using external/seed fallback.", str(e))
        if external_qs:
            return external_qs[0]
        matching = [q for q in seed_questions if q["topic"].lower() == topic.lower()]
        if not matching:
            matching = seed_questions
        fallback_q = min(matching, key=lambda q: abs(q["difficulty_rating"] - target_difficulty)).copy()
        
        if resume_data and candidate_projects:
            fallback_q["question_text"] = f"In your project '{candidate_projects[0]}', how did you handle {topic} challenges?"
        return fallback_q


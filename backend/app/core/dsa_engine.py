import json
import os
import logging
from typing import List, Dict, Any

logger = logging.getLogger("hiresense.dsa_engine")

MAPPING_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "skill_to_dsa_topics.json")

def load_dsa_mappings() -> Dict[str, Any]:
    if os.path.exists(MAPPING_PATH):
        with open(MAPPING_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"skill_mappings": {}, "dsa_topic_defaults": ["Arrays & Hashing", "Trees & Graphs"]}


def get_dsa_topics_for_skills(candidate_skills: List[str]) -> List[str]:
    mappings = load_dsa_mappings()
    skill_map = mappings.get("skill_mappings", {})
    defaults = mappings.get("dsa_topic_defaults", ["Arrays & Hashing"])

    target_dsa_topics = set()
    for skill in candidate_skills:
        skill_lower = skill.lower()
        if skill_lower in skill_map:
            target_dsa_topics.update(skill_map[skill_lower])

    if not target_dsa_topics:
        target_dsa_topics.update(defaults)

    return list(target_dsa_topics)


def select_dsa_questions_for_resume(
    candidate_skills: List[str],
    seed_questions: List[Dict[str, Any]],
    candidate_elo: float = 1200.0,
    limit: int = 4
) -> List[Dict[str, Any]]:
    """
    Module 3 — Surface 3-6 DSA questions mapped to candidate's parsed skills.
    """
    dsa_topics = get_dsa_topics_for_skills(candidate_skills)
    
    selected = []
    seen_ids = set()

    for topic in dsa_topics:
        # Match questions tagged with this DSA topic or general Data Structures topic
        matching = [
            q for q in seed_questions
            if q["id"] not in seen_ids and (
                q["topic"].lower() == topic.lower() or
                q["topic"].lower() == "data structures" or
                any(t.lower() in q.get("question_text", "").lower() for tt in dsa_topics for t in tt.split())
            )
        ]
        
        if matching:
            # Pick question closest to candidate Elo
            best_q = min(matching, key=lambda q: abs(q.get("difficulty_rating", 1200.0) - candidate_elo))
            best_q_copy = best_q.copy()
            best_q_copy["linked_skill"] = candidate_skills[0] if candidate_skills else "General DSA"
            selected.append(best_q_copy)
            seen_ids.add(best_q["id"])

        if len(selected) >= limit:
            break

    if len(selected) < limit and seed_questions:
        # Fill remaining limit with remaining seed questions
        for q in seed_questions:
            if q["id"] not in seen_ids:
                q_copy = q.copy()
                q_copy["linked_skill"] = "General DSA"
                selected.append(q_copy)
                seen_ids.add(q["id"])
                if len(selected) >= limit:
                    break

    return selected

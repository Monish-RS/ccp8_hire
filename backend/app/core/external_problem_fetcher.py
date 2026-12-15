import logging
import httpx
from typing import List, Dict, Any, Optional

logger = logging.getLogger("hiresense.external_problem_fetcher")

# Topic mapping from candidate skills to LeetCode tag slugs
LEETCODE_TAG_MAP = {
    "python": "array",
    "java": "array",
    "c++": "array",
    "algorithms": "algorithms",
    "data structures": "data-structures",
    "arrays": "array",
    "strings": "string",
    "hash table": "hash-table",
    "trees": "tree",
    "graphs": "graph",
    "dynamic programming": "dynamic-programming",
    "sql": "database",
    "database": "database",
    "postgresql": "database",
    "mysql": "database",
    "recursion": "recursion",
    "stack": "stack",
    "queue": "queue",
    "linked list": "linked-list"
}

# Curated GeeksforGeeks Interview Questions Fallback Store
GFG_TOPIC_QUESTIONS = {
    "dbms": [
        {
            "id": 801,
            "topic": "DBMS",
            "role": "Backend Engineer",
            "question_text": "Explain ACID properties in Database Management Systems and how transaction isolation levels impact concurrency.",
            "reference_answer": "ACID stands for Atomicity, Consistency, Isolation, and Durability. Isolation levels (Read Uncommitted, Read Committed, Repeatable Read, Serializable) prevent dirty reads, non-repeatable reads, and phantom reads using locking or MVCC.",
            "difficulty_rating": 1250.0,
            "source": "GeeksforGeeks",
            "source_url": "https://www.geeksforgeeks.org/acid-properties-in-dbms/"
        },
        {
            "id": 802,
            "topic": "DBMS",
            "role": "Database Engineer",
            "question_text": "What is Database Normalization (1NF, 2NF, 3NF, BCNF) and when should you intentionally denormalize?",
            "reference_answer": "Normalization eliminates data redundancy and insertion/deletion anomalies. Denormalization is used in read-heavy data warehouses to reduce complex JOIN operations and speed up queries.",
            "difficulty_rating": 1200.0,
            "source": "GeeksforGeeks",
            "source_url": "https://www.geeksforgeeks.org/database-normalization-introduction/"
        }
    ],
    "system design": [
        {
            "id": 803,
            "topic": "System Design",
            "role": "Software Architect",
            "question_text": "How would you design a rate limiter using Redis and the Sliding Window Log or Token Bucket algorithm?",
            "reference_answer": "Use Redis sorted sets (ZSET) or Lua scripts for atomic token bucket increments. Track timestamped request logs and prune timestamps older than the rate limiting window.",
            "difficulty_rating": 1400.0,
            "source": "GeeksforGeeks",
            "source_url": "https://www.geeksforgeeks.org/design-a-rate-limiter/"
        },
        {
            "id": 804,
            "topic": "System Design",
            "role": "Backend Engineer",
            "question_text": "Explain Consistent Hashing and its role in distributed caching systems like Memcached or DynamoDB.",
            "reference_answer": "Consistent Hashing maps both keys and node servers onto a circular hash ring (0 to 2^32-1). When a cache node is added or removed, only k/n keys need remapping rather than the entire keyspace.",
            "difficulty_rating": 1450.0,
            "source": "GeeksforGeeks",
            "source_url": "https://www.geeksforgeeks.org/consistent-hashing/"
        }
    ],
    "python": [
        {
            "id": 805,
            "topic": "Python",
            "role": "Python Developer",
            "question_text": "Explain the Python Global Interpreter Lock (GIL) and how multiprocessing differs from multithreading for I/O vs CPU bound tasks.",
            "reference_answer": "The GIL prevents multiple native threads from executing Python bytecodes simultaneously in CPython. Use asyncio/threading for I/O-bound tasks and multiprocessing/ProcessPoolExecutor for CPU-bound computation.",
            "difficulty_rating": 1300.0,
            "source": "GeeksforGeeks",
            "source_url": "https://www.geeksforgeeks.org/what-is-the-python-global-interpreter-lock-gil/"
        }
    ]
}


def fetch_leetcode_questions(topic: str, limit: int = 4) -> List[Dict[str, Any]]:
    """
    Fetch live problem set from LeetCode GraphQL API for topic tags.
    """
    tag_slug = LEETCODE_TAG_MAP.get(topic.lower(), "array")
    url = "https://leetcode.com/graphql"
    
    query = """
    query problemsetQuestionList($categorySlug: String, $limit: Int, $skip: Int, $filters: QuestionListFilterInput) {
      problemsetQuestionList: questionList(
        categorySlug: $categorySlug
        limit: $limit
        skip: $skip
        filters: $filters
      ) {
        questions: data {
          questionId
          title
          titleSlug
          difficulty
          topicTags {
            name
            slug
          }
        }
      }
    }
    """
    
    variables = {
        "categorySlug": "all-code-essentials",
        "limit": limit,
        "skip": 0,
        "filters": {"tags": [tag_slug]}
    }
    
    try:
        logger.info("[External API]: Querying LeetCode GraphQL for tag '%s'...", tag_slug)
        with httpx.Client(timeout=8.0) as client:
            resp = client.post(url, json={"query": query, "variables": variables})
            if resp.status_code == 200:
                data = resp.json()
                raw_questions = data.get("data", {}).get("problemsetQuestionList", {}).get("questions", [])
                
                formatted = []
                for q in raw_questions:
                    diff_str = q.get("difficulty", "Medium")
                    diff_rating = 1000.0 if diff_str == "Easy" else (1300.0 if diff_str == "Medium" else 1600.0)
                    
                    title = q.get("title", "")
                    slug = q.get("titleSlug", "")
                    
                    formatted.append({
                        "id": int(q.get("questionId", 9000)),
                        "topic": topic.capitalize(),
                        "role": "Software Engineer",
                        "question_text": f"[LeetCode Problem: {title}] Implement an optimal solution for the '{title}' problem. Detail the time and space complexity trade-offs.",
                        "reference_answer": f"Optimal solution for {title} requires analyzing time complexity (O(N) or O(N log N)) using hashing or two-pointers technique. Handle edge cases with empty or single-element inputs.",
                        "difficulty_rating": diff_rating,
                        "source": "LeetCode",
                        "source_url": f"https://leetcode.com/problems/{slug}/"
                    })
                if formatted:
                    return formatted
    except Exception as e:
        logger.warning("LeetCode API query failed or timed out: %s. Using local fallback.", str(e))
        
    return []


def fetch_gfg_questions(topic: str, limit: int = 4) -> List[Dict[str, Any]]:
    """
    Fetch GeeksforGeeks interview questions for specific CS topics.
    """
    topic_lower = topic.lower()
    matched = []
    
    for key, q_list in GFG_TOPIC_QUESTIONS.items():
        if key in topic_lower or topic_lower in key:
            matched.extend(q_list)
            
    if not matched:
        # Default GFG fallback
        matched = GFG_TOPIC_QUESTIONS.get("system design", []) + GFG_TOPIC_QUESTIONS.get("dbms", [])
        
    return matched[:limit]


def get_external_questions_for_skills(candidate_skills: List[str], limit: int = 6) -> List[Dict[str, Any]]:
    """
    Combine questions from LeetCode & GeeksforGeeks tailored to candidate skills.
    """
    results = []
    seen_ids = set()
    
    # 1. Fetch LeetCode questions for coding skills
    for skill in candidate_skills[:2]:
        lc_questions = fetch_leetcode_questions(skill, limit=2)
        for q in lc_questions:
            if q["id"] not in seen_ids:
                results.append(q)
                seen_ids.add(q["id"])
                
    # 2. Fetch GeeksforGeeks questions for CS & System topics
    for skill in candidate_skills:
        gfg_questions = fetch_gfg_questions(skill, limit=2)
        for q in gfg_questions:
            if q["id"] not in seen_ids:
                results.append(q)
                seen_ids.add(q["id"])
                
    return results[:limit]

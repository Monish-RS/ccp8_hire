import abc
import json
import logging
import httpx
from typing import Dict, Any, Optional
from app.config import settings

logger = logging.getLogger("hiresense.llm")

class AbstractLLMProvider(abc.ABC):
    @abc.abstractmethod
    def generate_completion(self, prompt: str, system_prompt: str = "", json_mode: bool = False) -> str:
        pass

    @abc.abstractmethod
    def evaluate_rubric(self, question: str, reference_answer: str, candidate_answer: str) -> Dict[str, Any]:
        """
        Evaluate candidate answer on clarity (0-10), correctness (0-10), completeness (0-10).
        Must return dict: {"clarity": float, "correctness": float, "completeness": float, "feedback": str}
        """
        pass


class MockLLMProvider(AbstractLLMProvider):
    """
    Deterministic Mock LLM Provider for zero API key local dev & testing.
    """
    def generate_completion(self, prompt: str, system_prompt: str = "", json_mode: bool = False) -> str:
        logger.info("[LLM Path Used]: MockLLMProvider (deterministic local fallback)")
        if json_mode:
            return json.dumps({
                "question_text": "Explain how you optimize SQL query execution plans using indexes.",
                "reference_answer": "Indexes create B-Tree lookup structures allowing O(log N) searches instead of full table scans.",
                "topic": "SQL",
                "difficulty_rating": 1250,
                "required_concepts": ["B-Tree", "EXPLAIN ANALYZE", "index scan"]
            })

        return "This is a mock LLM completion for interview context."

    def evaluate_rubric(self, question: str, reference_answer: str, candidate_answer: str) -> Dict[str, Any]:
        logger.info("[LLM Path Used]: MockLLMProvider rubric evaluation")
        cand_lower = candidate_answer.lower().strip()
        ref_words = set(reference_answer.lower().split())
        cand_words = set(cand_lower.split())

        if len(cand_lower) < 15:
            return {
                "clarity": 3.0,
                "correctness": 2.0,
                "completeness": 2.0,
                "strengths": ["Submitted an answer."],
                "gaps": ["Answer is far too brief and lacks technical depth."],
                "suggested_next_step": "Elaborate with specific architectural mechanisms, algorithms, or examples."
            }

        overlap_ratio = len(ref_words.intersection(cand_words)) / max(len(ref_words), 1)
        
        # Calculate sub-scores (0 to 10)
        clarity = min(10.0, max(5.0, 6.0 + (len(cand_words) / 20.0)))
        correctness = min(10.0, max(4.0, 5.0 + (overlap_ratio * 10.0)))
        completeness = min(10.0, max(4.0, 4.5 + (len(cand_words) / 15.0)))

        strengths = []
        gaps = []
        if correctness >= 7.0:
            strengths.append("Demonstrated solid understanding of core concepts.")
        else:
            gaps.append("Missed key terminology present in reference answer.")

        if clarity >= 7.0:
            strengths.append("Well-structured explanation.")
        else:
            gaps.append("Explanation could be clearer and more structured.")

        if not strengths:
            strengths.append("Clear attempt to answer the question.")
        if not gaps:
            gaps.append("Minor edge cases could be discussed further.")

        return {
            "clarity": round(clarity, 1),
            "correctness": round(correctness, 1),
            "completeness": round(completeness, 1),
            "strengths": strengths,
            "gaps": gaps,
            "suggested_next_step": "Review key reference terminology and practice detailing edge cases."
        }


class GroqLLMProvider(AbstractLLMProvider):
    def __init__(self, api_key: str = ""):
        self.api_key = api_key or settings.GROQ_API_KEY or settings.LLM_API_KEY
        self.base_url = "https://api.groq.com/openai/v1/chat/completions"
        self.model = "llama-3.1-70b-versatile"

    def generate_completion(self, prompt: str, system_prompt: str = "", json_mode: bool = False) -> str:
        if not self.api_key:
            logger.warning("Groq API key missing. Falling back to MockLLMProvider.")
            return MockLLMProvider().generate_completion(prompt, system_prompt, json_mode)
        
        logger.info("[LLM Path Used]: Groq API (%s)", self.model)
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt or "You are an expert technical interviewer."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.4
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(self.base_url, headers=headers, json=payload)
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error("Groq API call failed: %s. Falling back to MockLLMProvider.", str(e))
            return MockLLMProvider().generate_completion(prompt, system_prompt, json_mode)

    def evaluate_rubric(self, question: str, reference_answer: str, candidate_answer: str) -> Dict[str, Any]:
        prompt = f"""
Evaluate this candidate interview answer against the reference answer.
Question: {question}
Reference Answer: {reference_answer}
Candidate Answer: {candidate_answer}

Return JSON with exact keys:
{{
  "clarity": float (0-10),
  "correctness": float (0-10),
  "completeness": float (0-10),
  "strengths": list of strings,
  "gaps": list of strings,
  "suggested_next_step": string
}}
"""
        res_str = self.generate_completion(prompt, json_mode=True)
        try:
            return json.loads(res_str)
        except Exception:
            return MockLLMProvider().evaluate_rubric(question, reference_answer, candidate_answer)


class OpenAILLMProvider(AbstractLLMProvider):
    def __init__(self, api_key: str = ""):
        self.api_key = api_key or settings.OPENAI_API_KEY or settings.LLM_API_KEY
        self.base_url = "https://api.openai.com/v1/chat/completions"
        self.model = "gpt-4o-mini"

    def generate_completion(self, prompt: str, system_prompt: str = "", json_mode: bool = False) -> str:
        if not self.api_key:
            logger.warning("OpenAI API key missing. Falling back to MockLLMProvider.")
            return MockLLMProvider().generate_completion(prompt, system_prompt, json_mode)

        logger.info("[LLM Path Used]: OpenAI API (%s)", self.model)
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt or "You are an expert technical interviewer."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.4
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(self.base_url, headers=headers, json=payload)
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error("OpenAI API call failed: %s. Falling back to MockLLMProvider.", str(e))
            return MockLLMProvider().generate_completion(prompt, system_prompt, json_mode)

    def evaluate_rubric(self, question: str, reference_answer: str, candidate_answer: str) -> Dict[str, Any]:
        prompt = f"""
Evaluate this candidate interview answer against the reference answer.
Question: {question}
Reference Answer: {reference_answer}
Candidate Answer: {candidate_answer}

Return JSON with exact keys:
{{
  "clarity": float (0-10),
  "correctness": float (0-10),
  "completeness": float (0-10),
  "strengths": list of strings,
  "gaps": list of strings,
  "suggested_next_step": string
}}
"""
        res_str = self.generate_completion(prompt, json_mode=True)
        try:
            return json.loads(res_str)
        except Exception:
            return MockLLMProvider().evaluate_rubric(question, reference_answer, candidate_answer)


class GeminiLLMProvider(AbstractLLMProvider):
    def __init__(self, api_key: str = ""):
        self.api_key = api_key or settings.GEMINI_API_KEY or settings.LLM_API_KEY
        self.model = "gemini-1.5-flash"
        self.base_url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"

    def generate_completion(self, prompt: str, system_prompt: str = "", json_mode: bool = False) -> str:
        if not self.api_key:
            logger.warning("Gemini API key missing. Falling back to MockLLMProvider.")
            return MockLLMProvider().generate_completion(prompt, system_prompt, json_mode)

        logger.info("[LLM Path Used]: Google Gemini API (%s)", self.model)
        url = f"{self.base_url}?key={self.api_key}"
        
        full_text = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        payload = {
            "contents": [{"parts": [{"text": full_text}]}]
        }
        if json_mode:
            payload["generationConfig"] = {"responseMimeType": "application/json"}

        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            logger.error("Gemini API call failed: %s. Falling back to MockLLMProvider.", str(e))
            return MockLLMProvider().generate_completion(prompt, system_prompt, json_mode)

    def evaluate_rubric(self, question: str, reference_answer: str, candidate_answer: str) -> Dict[str, Any]:
        prompt = f"""
Evaluate this candidate interview answer against the reference answer.
Question: {question}
Reference Answer: {reference_answer}
Candidate Answer: {candidate_answer}

Return JSON with exact keys:
{{
  "clarity": float (0-10),
  "correctness": float (0-10),
  "completeness": float (0-10),
  "strengths": list of strings,
  "gaps": list of strings,
  "suggested_next_step": string
}}
"""
        res_str = self.generate_completion(prompt, json_mode=True)
        try:
            return json.loads(res_str)
        except Exception:
            return MockLLMProvider().evaluate_rubric(question, reference_answer, candidate_answer)


def get_llm_provider() -> AbstractLLMProvider:
    provider = settings.LLM_PROVIDER.lower()
    if provider == "gemini" or (settings.GEMINI_API_KEY and provider != "mock"):
        return GeminiLLMProvider()
    elif provider == "groq":
        return GroqLLMProvider()
    elif provider == "openai":
        return OpenAILLMProvider()
    return MockLLMProvider()

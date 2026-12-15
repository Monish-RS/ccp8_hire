from pydantic import BaseModel, EmailStr, Field
from typing import List, Dict, Any, Optional
import datetime

# --- Auth Schemas ---
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    full_name: str
    target_role: Optional[str] = "Software Engineer"

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    target_role: Optional[str]
    created_at: datetime.datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

# --- Resume Schemas ---
class ExperienceItem(BaseModel):
    title: str
    company: str
    duration: Optional[str] = None
    details: Optional[List[str]] = []

class EducationItem(BaseModel):
    degree: str
    institution: str
    year: Optional[str] = None

class ProjectItem(BaseModel):
    name: str
    description: Optional[str] = None
    technologies: Optional[List[str]] = []

class ParsedResumeSchema(BaseModel):
    name: Optional[str] = "Candidate"
    skills: List[str] = []
    experience: List[Dict[str, Any]] = []
    education: List[Dict[str, Any]] = []
    projects: List[Dict[str, Any]] = []
    unstructured_text: Optional[str] = ""

class ResumeUploadResponse(BaseModel):
    id: int
    filename: str
    parsed_data: ParsedResumeSchema

class JobMatchRequest(BaseModel):
    job_description: str

class SkillMatchResponse(BaseModel):
    match_score: float  # 0 to 100
    matched_skills: List[str]
    missing_skills: List[str]
    partial_matches: List[Dict[str, str]]  # e.g., [{"candidate_skill": "Flask", "required_skill": "FastAPI", "similarity": 0.72}]
    cluster_scores: Dict[str, float]
    fallback_used: str  # 'sentence-transformers' or 'tfidf'

# --- Interview & Evaluation Schemas ---
class SessionCreateRequest(BaseModel):
    target_role: str = "Software Engineer"
    resume_id: Optional[int] = None

class SessionResponse(BaseModel):
    session_id: int
    target_role: str
    status: str


class QuestionResponse(BaseModel):
    id: int
    topic: str
    role: Optional[str]
    question_text: str
    difficulty_rating: float

class AnswerSubmitRequest(BaseModel):
    session_id: int
    question_id: int
    answer_text: str

class RubricBreakdown(BaseModel):
    clarity: float  # 0-10
    correctness: float  # 0-10
    completeness: float  # 0-10

class CommunicationMetrics(BaseModel):
    filler_word_rate: float  # count per 100 words
    speaking_pace_wpm: float
    long_pauses_count: int
    detected_fillers: List[str] = []

class EvaluationFeedback(BaseModel):
    strengths: List[str]
    gaps: List[str]
    suggested_next_step: str
    rubric_breakdown: RubricBreakdown
    concepts_identified: List[str]
    missing_concepts: List[str]

class AnswerEvaluationResponse(BaseModel):
    answer_id: int
    final_score: float  # 0.0 to 1.0
    semantic_score: float
    keyword_score: float
    rubric_score: float  # 0-10 averaged
    feedback: EvaluationFeedback
    communication_metrics: Optional[CommunicationMetrics] = None
    updated_topic_elo: float
    next_review_days: int

# --- Analytics & Dashboard Schemas ---
class TopicSkillProfile(BaseModel):
    topic: str
    elo_rating: float
    interval: int
    repetitions: int
    next_review_at: datetime.datetime

class DashboardAnalyticsResponse(BaseModel):
    user_id: int
    total_sessions: int
    total_answers: int
    overall_average_score: float
    topic_ratings: List[TopicSkillProfile]
    score_history: List[Dict[str, Any]]
    weakest_topics: List[str]

class ReviewQueueItem(BaseModel):
    topic: str
    elo_rating: float
    interval: int
    repetitions: int
    due_status: str  # 'due_today', 'overdue', 'upcoming'
    next_review_at: datetime.datetime

# --- Module 1-5 Schemas ---
class CommunitySchema(BaseModel):
    id: str
    name: str
    description: str
    associated_topics: List[str]

class AptitudeQuestionResponse(BaseModel):
    id: int
    category: str
    difficulty: str
    question_text: str
    options: List[str]

class AptitudeSubmitRequest(BaseModel):
    question_id: int
    selected_option: int

class AptitudeSubmitResponse(BaseModel):
    correct: bool
    correct_option: int
    explanation: str
    category_elo: float
    rating_change: float

class DSAQuestionResponse(BaseModel):
    id: int
    topic: str
    linked_skill: str
    question_text: str
    difficulty_rating: float

class AssessmentStartRequest(BaseModel):
    resume_id: Optional[int] = None
    target_role: Optional[str] = "Software Engineer"

class AssessmentSubmitResponseRequest(BaseModel):
    assessment_id: int
    section_type: str  # 'community', 'aptitude', 'dsa', 'technical'
    question_id: int
    user_answer: str
    selected_option: Optional[int] = None

class AssessmentResultsResponse(BaseModel):
    assessment_id: int
    user_id: int
    status: str
    total_score: float
    section_scores: Dict[str, float]
    responses_breakdown: List[Dict[str, Any]]


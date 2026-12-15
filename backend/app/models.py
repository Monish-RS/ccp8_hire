import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    target_role = Column(String(255), nullable=True, default="Software Engineer")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    sessions = relationship("InterviewSession", back_populates="user", cascade="all, delete-orphan")
    skill_profiles = relationship("SkillProfile", back_populates="user", cascade="all, delete-orphan")
    answers = relationship("Answer", back_populates="user", cascade="all, delete-orphan")


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    raw_text = Column(Text, nullable=True)
    parsed_data = Column(JSON, nullable=True)  # { name, skills, experience, education, projects }
    uploaded_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="resumes")


class SkillProfile(Base):
    __tablename__ = "skill_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    topic = Column(String(100), nullable=False, index=True)
    elo_rating = Column(Float, default=1200.0, nullable=False)
    
    # SM-2 Spaced Repetition Fields
    ease_factor = Column(Float, default=2.5, nullable=False)
    interval = Column(Integer, default=1, nullable=False)  # in days
    repetitions = Column(Integer, default=0, nullable=False)
    next_review_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User", back_populates="skill_profiles")


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String(100), nullable=False, index=True)
    role = Column(String(100), nullable=True, default="Software Engineer")
    question_text = Column(Text, nullable=False)
    reference_answer = Column(Text, nullable=False)
    difficulty_rating = Column(Float, default=1200.0, nullable=False)
    required_concepts = Column(JSON, nullable=True)  # ["recursion", "time complexity"]
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=True)
    target_role = Column(String(255), nullable=False)
    status = Column(String(50), default="active")  # 'active', 'completed'
    total_score = Column(Float, default=0.0)
    started_at = Column(DateTime, default=datetime.datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="sessions")
    answers = relationship("Answer", back_populates="session", cascade="all, delete-orphan")


class Answer(Base):
    __tablename__ = "answers"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("interview_sessions.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    answer_text = Column(Text, nullable=False)
    audio_path = Column(String(500), nullable=True)
    
    # Sub-scores and Explainable Feedback
    final_score = Column(Float, nullable=False)
    semantic_score = Column(Float, nullable=False)
    keyword_score = Column(Float, nullable=False)
    rubric_score = Column(Float, nullable=False)
    
    feedback = Column(JSON, nullable=False)  # {strengths, gaps, suggested_next_step, breakdown}
    communication_metrics = Column(JSON, nullable=True)  # {filler_rate, wpm, pauses}
    answered_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="answers")
    session = relationship("InterviewSession", back_populates="answers")
    question = relationship("Question")


class AptitudeQuestion(Base):
    __tablename__ = "aptitude_questions"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(50), nullable=False, index=True)  # 'quantitative', 'logical', 'verbal'
    difficulty = Column(String(50), nullable=False, default="medium")  # 'easy', 'medium', 'hard'
    question_text = Column(Text, nullable=False)
    options = Column(JSON, nullable=False)  # ["Option A", "Option B", "Option C", "Option D"]
    correct_option = Column(Integer, nullable=False)  # 0, 1, 2, or 3
    explanation = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class Assessment(Base):
    __tablename__ = "assessments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=True)
    target_role = Column(String(255), nullable=False, default="Software Engineer")
    status = Column(String(50), default="in_progress")  # 'in_progress', 'completed'
    total_score = Column(Float, default=0.0)
    section_scores = Column(JSON, nullable=True)  # {"community": 85.0, "aptitude": 90.0, "dsa": 78.0, "technical": 88.0}
    started_at = Column(DateTime, default=datetime.datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    responses = relationship("AssessmentResponse", back_populates="assessment", cascade="all, delete-orphan")


class AssessmentResponse(BaseModel if False else Base):
    __tablename__ = "assessment_responses"

    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    section_type = Column(String(50), nullable=False)  # 'community', 'aptitude', 'dsa', 'technical'
    question_id = Column(Integer, nullable=False)
    user_answer = Column(Text, nullable=False)
    is_correct = Column(Boolean, nullable=True)
    score = Column(Float, nullable=False, default=0.0)
    evaluation_details = Column(JSON, nullable=True)
    answered_at = Column(DateTime, default=datetime.datetime.utcnow)

    assessment = relationship("Assessment", back_populates="responses")


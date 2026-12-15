import json
import os
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import engine, Base, SessionLocal
from app.models import Question, AptitudeQuestion
from app.routers import auth, resume, interview, analytics, dsa, community, aptitude, assessment

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("hiresense.main")

# Create Database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    description="Full-Stack AI-Powered Interview Preparation Platform API",
    version="1.0.0"
)

# CORS Middleware setup
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth.router)
app.include_router(resume.router)
app.include_router(interview.router)
app.include_router(analytics.router)
app.include_router(dsa.router)
app.include_router(community.router)
app.include_router(aptitude.router)
app.include_router(assessment.router)


@app.on_event("startup")
def seed_database():
    """Seed questions and aptitude bank into database on startup if tables are empty."""
    db = SessionLocal()
    try:
        count = db.query(Question).count()
        if count == 0:
            seed_path = os.path.join(os.path.dirname(__file__), "data", "seed_questions.json")
            if os.path.exists(seed_path):
                with open(seed_path, "r", encoding="utf-8") as f:
                    seed_questions = json.load(f)
                    for item in seed_questions:
                        q = Question(
                            topic=item["topic"],
                            role=item.get("role", "Software Engineer"),
                            question_text=item["question_text"],
                            reference_answer=item["reference_answer"],
                            difficulty_rating=item.get("difficulty_rating", 1200.0),
                            required_concepts=item.get("required_concepts", [])
                        )
                        db.add(q)
                    db.commit()
                    logger.info("Successfully seeded %d initial interview questions.", len(seed_questions))

        apt_count = db.query(AptitudeQuestion).count()
        if apt_count == 0:
            apt_path = os.path.join(os.path.dirname(__file__), "data", "seed_aptitude.json")
            if os.path.exists(apt_path):
                with open(apt_path, "r", encoding="utf-8") as f:
                    seed_apt = json.load(f)
                    for item in seed_apt:
                        aq = AptitudeQuestion(
                            category=item["category"],
                            difficulty=item["difficulty"],
                            question_text=item["question_text"],
                            options=item["options"],
                            correct_option=item["correct_option"],
                            explanation=item.get("explanation")
                        )
                        db.add(aq)
                    db.commit()
                    logger.info("Successfully seeded %d aptitude questions.", len(seed_apt))
    except Exception as e:
        logger.error("Error seeding initial data: %s", str(e))
    finally:
        db.close()



@app.get("/")
def root_health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "llm_provider": settings.LLM_PROVIDER,
        "version": "1.0.0"
    }

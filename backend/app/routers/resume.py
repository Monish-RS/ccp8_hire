from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Resume, SkillProfile
from app.auth import get_current_user
from app.schemas import ResumeUploadResponse, JobMatchRequest, SkillMatchResponse, ParsedResumeSchema
from app.core.resume_parser import parse_resume_hybrid
from app.core.skill_matcher import calculate_match_score

router = APIRouter(prefix="/resume", tags=["Resume"])

@router.post("/upload", response_model=ResumeUploadResponse)
async def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are supported."
        )

    content = await file.read()
    parsed_data = parse_resume_hybrid(content)

    resume = Resume(
        user_id=current_user.id,
        filename=file.filename,
        raw_text=parsed_data.get("unstructured_text", ""),
        parsed_data=parsed_data
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    # Seed user skill profiles from extracted skills
    for skill in parsed_data.get("skills", []):
        existing_sp = db.query(SkillProfile).filter(
            SkillProfile.user_id == current_user.id,
            SkillProfile.topic == skill
        ).first()
        if not existing_sp:
            sp = SkillProfile(
                user_id=current_user.id,
                topic=skill,
                elo_rating=1200.0
            )
            db.add(sp)
    db.commit()

    return ResumeUploadResponse(
        id=resume.id,
        filename=resume.filename,
        parsed_data=ParsedResumeSchema(**parsed_data)
    )

@router.post("/{id}/match", response_model=SkillMatchResponse)
def match_resume_to_jd(
    id: int,
    req: JobMatchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    resume = db.query(Resume).filter(Resume.id == id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found."
        )

    candidate_skills = resume.parsed_data.get("skills", [])
    match_res = calculate_match_score(candidate_skills, req.job_description)

    # Automatically create topic profiles for missing/target skills so Algorithm 3 targets them
    for missing_skill in match_res.get("missing_skills", []):
        existing_sp = db.query(SkillProfile).filter(
            SkillProfile.user_id == current_user.id,
            SkillProfile.topic == missing_skill
        ).first()
        if not existing_sp:
            sp = SkillProfile(
                user_id=current_user.id,
                topic=missing_skill,
                elo_rating=1050.0  # lower initial Elo for gap skills to prioritize practice
            )
            db.add(sp)
    db.commit()

    return SkillMatchResponse(**match_res)

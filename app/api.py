"""
API Routes for Resume-Job Matcher
Phases 1-6: Complete Resume Analysis & Matching
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Dict, Optional, List
from uuid import uuid4
import io
import logging

from app.core.parser import extract_text
from app.core.cleaner import clean_text
from app.core.skills import SkillExtractor
from app.core.scorer import ATSScorer
from app.core.recommender import ResumeRecommender
from app.core.embeddings import EmbeddingEngine

logger = logging.getLogger(__name__)

router = APIRouter()

# In-memory store for latest match results so they can be fetched via GET
RESULT_STORE: Dict[str, Dict] = {}
LAST_RESULT_ID: Optional[str] = None


def save_result(response: Dict) -> Dict:
    """Attach a result id + URL and store for later GET access."""
    result_id = uuid4().hex
    result_url = f"/api/v1/result/{result_id}"
    response_with_ids = {**response, 'result_id': result_id, 'result_url': result_url}
    RESULT_STORE[result_id] = response_with_ids
    global LAST_RESULT_ID
    LAST_RESULT_ID = result_id
    return response_with_ids


def _infer_file_ext(upload: UploadFile) -> str:
    """Infer file extension from filename and content_type, fallback to .txt."""
    name = upload.filename or ""
    content_type = (upload.content_type or "").lower()

    # Try filename
    if "." in name:
        ext = "." + name.split(".")[-1].lower()
        if ext in {".pdf", ".docx", ".txt"}:
            return ext

    # Try content type
    ct_map = {
        "application/pdf": ".pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
        "text/plain": ".txt",
    }
    if content_type in ct_map:
        return ct_map[content_type]

    # Fallback
    return ".txt"

# Request models
class TextMatchRequest(BaseModel):
    resume_text: str
    job_description_text: str


class ParseTextRequest(BaseModel):
    text: str


class MatchResponse(BaseModel):
    status: str
    score: float
    score_breakdown: Dict
    matched_skills: List[str]
    missing_skills: List[str]
    matched_keywords: List[str]
    missing_keywords: List[str]
    recommendations: List[Dict]
    result_id: Optional[str] = None
    result_url: Optional[str] = None


@router.post("/parse")
async def parse_document(
    file: UploadFile = File(..., description="Resume or Job Description file (PDF, DOCX, TXT)")
) -> Dict:
    """
    Parse a resume or job description and extract text.
    
    **Phase 1 Endpoint**
    
    Args:
        file: Uploaded document file
        
    Returns:
        JSON with extracted text and metadata
    """
    
    # Infer file type safely
    file_ext = _infer_file_ext(file)
    
    try:
        # Read file content
        content = await file.read()
        file_obj = io.BytesIO(content)
        
        logger.info(f"Processing {file.filename} ({len(content)} bytes)")
        
        # Extract text
        text = extract_text(file_obj, file_type=file_ext)
        
        if not text.strip():
            raise HTTPException(
                status_code=422,
                detail="No text could be extracted from the file"
            )
        
        # Return parsed data
        response = {
            "status": "success",
            "filename": file.filename,
            "file_type": file_ext,
            "text": text,
            "metadata": {
                "character_count": len(text),
                "word_count": len(text.split()),
                "line_count": len(text.splitlines())
            }
        }
        
        logger.info(f"Successfully parsed {file.filename}: {len(text)} characters")
        
        return response
    
    except HTTPException:
        raise
    
    except Exception as e:
        logger.error(f"Error parsing {file.filename}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to parse document: {str(e)}"
        )


@router.post("/parse/batch")
async def parse_batch(
    resume: UploadFile = File(..., description="Resume file"),
    job_description: UploadFile = File(..., description="Job description file")
) -> Dict:
    """
    Parse both resume and job description in one request.
    
    **Phase 1 Endpoint**
    
    Returns:
        JSON with both parsed documents
    """
    
    try:
        # Parse resume
        resume_content = await resume.read()
        resume_ext = _infer_file_ext(resume)
        resume_text = extract_text(io.BytesIO(resume_content), file_type=resume_ext)
        
        # Parse job description
        jd_content = await job_description.read()
        jd_ext = _infer_file_ext(job_description)
        jd_text = extract_text(io.BytesIO(jd_content), file_type=jd_ext)
        
        return {
            "status": "success",
            "resume": {
                "filename": resume.filename,
                "text": resume_text,
                "char_count": len(resume_text)
            },
            "job_description": {
                "filename": job_description.filename,
                "text": jd_text,
                "char_count": len(jd_text)
            }
        }
    
    except Exception as e:
        logger.error(f"Batch parsing error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to parse documents: {str(e)}"
        )


# ===== PHASE 2-6: FULL MATCHING PIPELINE =====

@router.post("/match")
async def match_resume_to_job(
    resume: UploadFile = File(..., description="Resume file (PDF/DOCX/TXT)"),
    job_description: UploadFile = File(..., description="Job description file (PDF/DOCX/TXT)")
) -> MatchResponse:
    """
    Complete resume-to-job matching pipeline.
    
    **Phases 2-6 Endpoints Combined**
    
    Process:
    1. Parse files (Phase 1)
    2. Clean text (Phase 2)
    3. Extract skills (Phase 3)
    4. Compute semantic similarity (Phase 4)
    5. Score with ATS (Phase 5)
    6. Generate recommendations (Phase 6)
    
    Returns:
        Comprehensive match analysis
    """
    
    try:
        # ===== PHASE 1: PARSE FILES =====
        resume_content = await resume.read()
        resume_ext = _infer_file_ext(resume)
        resume_text_raw = extract_text(io.BytesIO(resume_content), file_type=resume_ext)
        
        jd_content = await job_description.read()
        jd_ext = _infer_file_ext(job_description)
        jd_text_raw = extract_text(io.BytesIO(jd_content), file_type=jd_ext)
        
        logger.info(f"Parsed {resume.filename} and {job_description.filename}")
        
        # ===== PHASE 2: CLEAN TEXT =====
        resume_text = clean_text(resume_text_raw)
        jd_text = clean_text(jd_text_raw)
        
        logger.info("Text cleaned and normalized")
        
        # ===== PHASE 3: EXTRACT SKILLS =====
        skill_extractor = SkillExtractor()
        resume_skills_result = skill_extractor.extract_skills(resume_text)
        jd_skills_result = skill_extractor.extract_skills(jd_text)
        
        resume_skills = resume_skills_result['skills']
        job_skills = jd_skills_result['skills']
        
        logger.info(f"Resume skills: {len(resume_skills)}, Job skills: {len(job_skills)}")
        
        # ===== PHASE 4: COMPUTE SEMANTIC SIMILARITY =====
        semantic_score = 0.0
        embedding_engine = EmbeddingEngine()
        
        if embedding_engine.is_available():
            semantic_score = embedding_engine.similarity(resume_text, jd_text)
            logger.info(f"Semantic similarity: {semantic_score:.2%}")
        else:
            logger.warning("Embedding model not available, semantic score = 0")
        
        # ===== PHASE 5: ATS SCORING =====
        scorer = ATSScorer()
        score_breakdown = scorer.score(
            resume_text, jd_text,
            resume_skills, job_skills,
            semantic_score
        )
        
        logger.info(f"ATS Score: {score_breakdown.final_score:.2%}")
        
        # ===== PHASE 6: RECOMMENDATIONS =====
        recommender = ResumeRecommender()
        recommendations = recommender.generate_recommendations(
            resume_text, jd_text,
            resume_skills, job_skills,
            score_breakdown.missing_keywords,
            score_breakdown.final_score
        )
        
        # Format recommendations for API response
        recommendations_list = [
            {
                'type': rec.type,
                'priority': rec.priority,
                'title': rec.title,
                'description': rec.description,
                'impact': rec.impact,
                'example': rec.example
            }
            for rec in recommendations
        ]
        
        logger.info(f"Generated {len(recommendations)} recommendations")
        
        # ===== BUILD RESPONSE =====
        response = {
            'status': 'success',
            'score': score_breakdown.final_score,
            'score_breakdown': {
                'keyword_score': score_breakdown.keyword_score,
                'skill_score': score_breakdown.skill_score,
                'semantic_score': score_breakdown.semantic_score,
                'final_score': score_breakdown.final_score
            },
            'matched_skills': sorted(list(score_breakdown.matched_skills)),
            'missing_skills': sorted(list(score_breakdown.missing_skills)),
            'matched_keywords': score_breakdown.matched_keywords,
            'missing_keywords': score_breakdown.missing_keywords,
            'recommendations': recommendations_list
        }

        # Save result for retrieval via GET
        return save_result(response)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Matching error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to match resume: {str(e)}"
        )


@router.post("/match/text")
async def match_text(request: TextMatchRequest) -> MatchResponse:
    """
    Match resume and job description provided as text strings.
    
    Useful for testing and when files aren't needed.
    """
    
    try:
        resume_text_raw = request.resume_text
        jd_text_raw = request.job_description_text
        
        # ===== PHASE 2: CLEAN TEXT =====
        resume_text = clean_text(resume_text_raw)
        jd_text = clean_text(jd_text_raw)
        
        # ===== PHASE 3: EXTRACT SKILLS =====
        skill_extractor = SkillExtractor()
        resume_skills_result = skill_extractor.extract_skills(resume_text)
        jd_skills_result = skill_extractor.extract_skills(jd_text)
        
        resume_skills = resume_skills_result['skills']
        job_skills = jd_skills_result['skills']
        
        # ===== PHASE 4: COMPUTE SEMANTIC SIMILARITY =====
        semantic_score = 0.0
        embedding_engine = EmbeddingEngine()
        
        if embedding_engine.is_available():
            semantic_score = embedding_engine.similarity(resume_text, jd_text)
        
        # ===== PHASE 5: ATS SCORING =====
        scorer = ATSScorer()
        score_breakdown = scorer.score(
            resume_text, jd_text,
            resume_skills, job_skills,
            semantic_score
        )
        
        # ===== PHASE 6: RECOMMENDATIONS =====
        recommender = ResumeRecommender()
        recommendations = recommender.generate_recommendations(
            resume_text, jd_text,
            resume_skills, job_skills,
            score_breakdown.missing_keywords,
            score_breakdown.final_score
        )
        
        recommendations_list = [
            {
                'type': rec.type,
                'priority': rec.priority,
                'title': rec.title,
                'description': rec.description,
                'impact': rec.impact,
                'example': rec.example
            }
            for rec in recommendations
        ]
        
        response = {
            'status': 'success',
            'score': score_breakdown.final_score,
            'score_breakdown': {
                'keyword_score': score_breakdown.keyword_score,
                'skill_score': score_breakdown.skill_score,
                'semantic_score': score_breakdown.semantic_score,
                'final_score': score_breakdown.final_score
            },
            'matched_skills': sorted(list(score_breakdown.matched_skills)),
            'missing_skills': sorted(list(score_breakdown.missing_skills)),
            'matched_keywords': score_breakdown.matched_keywords,
            'missing_keywords': score_breakdown.missing_keywords,
            'recommendations': recommendations_list
        }

        # Save result for retrieval via GET
        return save_result(response)
    
    except Exception as e:
        logger.error(f"Text matching error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to match: {str(e)}"
        )


@router.get("/result/{result_id}")
async def get_match_result(result_id: str) -> Dict:
    """Fetch a previously computed match result via GET."""
    result = RESULT_STORE.get(result_id)
    if not result:
        raise HTTPException(status_code=404, detail="Result not found or expired")
    return result


@router.get("/result/latest")
async def get_latest_result() -> Dict:
    """Fetch the most recent match result without needing the id."""
    if not LAST_RESULT_ID:
        raise HTTPException(status_code=404, detail="No results available yet")
    result = RESULT_STORE.get(LAST_RESULT_ID)
    if not result:
        raise HTTPException(status_code=404, detail="Latest result expired")
    return result


@router.get("/parse/text")
async def parse_text_get(text: str) -> Dict:
    """Parse pasted text via GET for quick browser checks."""
    try:
        cleaned = clean_text(text)
        return {
            "status": "success",
            "input_length": len(text or ""),
            "cleaned_length": len(cleaned),
            "metadata": {
                "word_count": len(cleaned.split()),
                "line_count": len(cleaned.splitlines()),
            },
            "text": cleaned,
        }
    except Exception as e:
        logger.error(f"Parse text error (GET): {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to parse text: {str(e)}")


@router.post("/parse/text")
async def parse_text_post(request: ParseTextRequest) -> Dict:
    """Parse pasted text via POST; returns cleaned text and metadata."""
    try:
        cleaned = clean_text(request.text)
        return {
            "status": "success",
            "input_length": len(request.text or ""),
            "cleaned_length": len(cleaned),
            "metadata": {
                "word_count": len(cleaned.split()),
                "line_count": len(cleaned.splitlines()),
            },
            "text": cleaned,
        }
    except Exception as e:
        logger.error(f"Parse text error (POST): {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to parse text: {str(e)}")


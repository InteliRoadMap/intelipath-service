from fastapi import APIRouter, Depends, HTTPException
import requests
from app.api.security import verify_api_key
from app.schemas.extraction import ExtractRequest, SkillExtractRequest, SkillExtractResponse
import re
import asyncio
from typing import List
from app.services.markitdown_service import extract_markdown_from_url
from app.services import llm_service
import logging

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

router = APIRouter(dependencies=[Depends(verify_api_key)])

@router.post("/extract")
async def extract_content(request: ExtractRequest):
    logger.info(f"Received extraction request for URL: {request.url}")
    try:
        markdown_text = extract_markdown_from_url(request.url)
        return {"markdown": markdown_text}
    except requests.exceptions.RequestException as e:
        logger.error(f"Error downloading file: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error downloading file from URL: {str(e)}")
    except Exception as e:
        logger.error(f"MarkItDown error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error parsing file: {str(e)}")

COMMON_SKILLS = [
    "ReactJS", "Vue", "Angular", "NodeJS", "Spring Boot", "Java", "Python", 
    "Django", "Flask", "C#", ".NET", "PHP", "Laravel", "Ruby", "Rails", 
    "Go", "Golang", "Rust", "C++", "C", "TypeScript", "JavaScript", 
    "HTML", "CSS", "SQL", "MySQL", "PostgreSQL", "MongoDB", "NoSQL", 
    "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Linux", "Git", 
    "REST API", "GraphQL", "Microservices", "Machine Learning", "AI", 
    "Data Science", "DevOps", "CI/CD", "Agile", "Scrum"
]

# Pre-compile the keyword patterns once (used as the fallback when AI is off).
_SKILL_PATTERNS = {
    skill: re.compile(rf"(?<![a-zA-Z0-9]){re.escape(skill)}(?![a-zA-Z0-9])", re.IGNORECASE)
    for skill in COMMON_SKILLS
}


def _regex_extract(desc: str) -> List[str]:
    """Fallback: keyword matching against the fixed COMMON_SKILLS list."""
    if not desc:
        return []
    return [skill for skill, pattern in _SKILL_PATTERNS.items() if pattern.search(desc)]


def _extract_one(desc: str) -> List[str]:
    """Prefer the LLM; fall back to keyword matching if AI is off or fails."""
    if not desc:
        return []
    if llm_service.is_enabled():
        ai_skills = llm_service.extract_skills(desc)
        if ai_skills is not None:
            return ai_skills
    return _regex_extract(desc)


@router.post("/extract-skills", response_model=SkillExtractResponse)
async def extract_skills(request: SkillExtractRequest):
    mode = "AI" if llm_service.is_enabled() else "keyword"
    logger.info(f"Received skill extraction request for {len(request.descriptions)} descriptions ({mode} mode)")

    # Offload the (blocking) work to a thread so the event loop stays free.
    results = await asyncio.to_thread(lambda: [_extract_one(d) for d in request.descriptions])

    logger.info("Skill extraction completed successfully")
    return SkillExtractResponse(skills_per_doc=results)

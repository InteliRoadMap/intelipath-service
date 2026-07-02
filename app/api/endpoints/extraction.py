from fastapi import APIRouter, Depends, HTTPException
import requests
from app.api.security import verify_api_key
from app.schemas.extraction import ExtractRequest, SkillExtractRequest, SkillExtractResponse
import re
from app.services.markitdown_service import extract_markdown_from_url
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

@router.post("/extract-skills", response_model=SkillExtractResponse)
async def extract_skills(request: SkillExtractRequest):
    logger.info(f"Received skill extraction request for {len(request.descriptions)} descriptions")
    results = []
    
    # Compile regex dynamically. Use custom boundaries for special characters
    skill_patterns = {}
    for skill in COMMON_SKILLS:
        escaped = re.escape(skill)
        pattern = rf"(?<![a-zA-Z0-9]){escaped}(?![a-zA-Z0-9])"
        skill_patterns[skill] = re.compile(pattern, re.IGNORECASE)
    
    for desc in request.descriptions:
        if not desc:
            results.append([])
            continue
            
        extracted = set()
        for skill, pattern in skill_patterns.items():
            if pattern.search(desc):
                extracted.add(skill)
                
        results.append(list(extracted))
        
    logger.info("Skill extraction completed successfully")
    return SkillExtractResponse(skills_per_doc=results)

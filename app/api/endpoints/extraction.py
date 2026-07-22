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

# What a job post might say, mapped to the one name the backend's skill catalog uses.
#
# Every name emitted here is looked up in that catalog, and anything unrecognised is
# inserted as a brand new skill. So a spelling that only exists here does not fail
# loudly — it silently forks the catalog. "ReactJS" and "React", "HTML" and "HTML5",
# "Go" and "Golang" are the same skill to a reader and two unrelated rows to a join,
# which is how the catalog reached 300 entries with 138 of them on no roadmap at all.
#
# Keys are what a posting writes; values are the catalog spelling. Keep the values in
# step with the `skills` table.
SKILL_ALIASES = {
    "ReactJS": "React",
    "React.js": "React",
    "Vue.js": "Vue",
    "VueJS": "Vue",
    "NodeJS": "Node.js",
    "Node": "Node.js",
    "Golang": "Go",
    "HTML": "HTML5",
    "HTML5": "HTML5",
    "CSS": "CSS3",
    "CSS3": "CSS3",
    "REST API": "REST",
    "RESTful": "REST",
    "Postgres": "PostgreSQL",
    "K8s": "Kubernetes",
}

COMMON_SKILLS = [
    "React", "Vue", "Angular", "Node.js", "Spring Boot", "Java", "Python",
    "Django", "Flask", "C#", ".NET", "PHP", "Laravel", "Ruby", "Rails",
    "Go", "Rust", "C++", "C", "TypeScript", "JavaScript",
    "HTML5", "CSS3", "SQL", "MySQL", "PostgreSQL", "MongoDB", "NoSQL",
    "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Linux", "Git",
    "REST", "GraphQL", "Microservices", "Machine Learning", "AI",
    "Data Science", "DevOps", "CI/CD", "Agile", "Scrum",
]

# Search for every spelling, report the canonical one. Sorted longest-first so
# "Node.js" is tried before "Node" and the specific alias wins.
_SEARCH_TERMS = sorted(
    {term: SKILL_ALIASES.get(term, term) for term in COMMON_SKILLS + list(SKILL_ALIASES)}.items(),
    key=lambda item: len(item[0]),
    reverse=True,
)

_SKILL_PATTERNS = [
    (canonical, re.compile(rf"(?<![a-zA-Z0-9]){re.escape(term)}(?![a-zA-Z0-9])", re.IGNORECASE))
    for term, canonical in _SEARCH_TERMS
]


def canonical_skill(name: str) -> str:
    """The catalog spelling for a skill name, whoever produced it."""
    if not name:
        return name
    trimmed = name.strip()
    for term, canonical in _SEARCH_TERMS:
        if term.lower() == trimmed.lower():
            return canonical
    return trimmed


def _regex_extract(desc: str) -> List[str]:
    """Fallback: keyword matching when the LLM is off or fails."""
    if not desc:
        return []
    found = []
    for canonical, pattern in _SKILL_PATTERNS:
        if canonical not in found and pattern.search(desc):
            found.append(canonical)
    return found


def _extract_one(desc: str) -> List[str]:
    """Prefer the LLM; fall back to keyword matching if AI is off or fails."""
    if not desc:
        return []
    if llm_service.is_enabled():
        ai_skills = llm_service.extract_skills(desc)
        if ai_skills is not None:
            # The LLM writes whatever the posting called it. Canonicalise here too, or
            # turning AI on quietly forks the catalog the same way the old list did.
            seen = []
            for skill in ai_skills:
                canonical = canonical_skill(skill)
                if canonical and canonical not in seen:
                    seen.append(canonical)
            return seen
    return _regex_extract(desc)


@router.post("/extract-skills", response_model=SkillExtractResponse)
async def extract_skills(request: SkillExtractRequest):
    mode = "AI" if llm_service.is_enabled() else "keyword"
    logger.info(f"Received skill extraction request for {len(request.descriptions)} descriptions ({mode} mode)")

    # Offload the (blocking) work to a thread so the event loop stays free.
    results = await asyncio.to_thread(lambda: [_extract_one(d) for d in request.descriptions])

    logger.info("Skill extraction completed successfully")
    return SkillExtractResponse(skills_per_doc=results)

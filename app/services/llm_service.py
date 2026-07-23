"""
Thin, provider-agnostic LLM wrapper for the Intelipath AI service.

Uses the OpenAI Python SDK, which speaks the OpenAI-compatible protocol shared by
OpenAI, Google Gemini (compat endpoint), OpenRouter, Groq, local servers, etc.
Point it wherever you want via llm_base_url / llm_model / llm_api_key in .env.

Everything here is synchronous; call it from async endpoints with
`asyncio.to_thread(...)` so the event loop is not blocked. The client is created
lazily so importing this module never fails when no key is configured.

`complete_json()` is a generic helper other AI text tasks can reuse.
"""

import json
import logging
from typing import List, Optional

from app.config.config import settings

logger = logging.getLogger(__name__)

_client = None


def is_enabled() -> bool:
    """True when an API key is configured, i.e. AI features should be used."""
    return bool(settings.llm_api_key)


def _get_client():
    """Lazily build (and cache) the OpenAI client. Returns None if disabled."""
    global _client
    if not is_enabled():
        return None
    if _client is None:
        # Imported here so the dependency is only required when AI is enabled.
        from openai import OpenAI

        _client = OpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url)
        logger.info("LLM client initialised (model=%s, base_url=%s)", settings.llm_model, settings.llm_base_url)
    return _client


def complete_text(system_prompt: str, user_prompt: str) -> Optional[str]:
    """
    Run a chat completion and return the raw response text (a JSON string when the
    prompt asks for JSON). Returns None if AI is disabled or the call fails. Use
    this when the caller wants the raw content; use complete_json to get it parsed.
    """
    client = _get_client()
    if client is None:
        return None
    try:
        response = client.chat.completions.create(
            model=settings.llm_model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content
    except Exception as exc:  # noqa: BLE001 - callers fall back to regex
        logger.error("LLM completion failed: %s", exc)
        return None


def complete_json(system_prompt: str, user_prompt: str) -> Optional[dict]:
    """
    Run a chat completion that must return a single JSON object. Returns the
    parsed dict, or None if AI is disabled or the call/parse fails.
    """
    content = complete_text(system_prompt, user_prompt)
    if not content:
        return None
    try:
        return json.loads(content)
    except (ValueError, TypeError) as exc:
        logger.error("LLM JSON parse failed: %s", exc)
        return None


_SKILL_SYSTEM_PROMPT = (
    "You are a technical recruiter extracting the concrete technology and "
    "professional skills required by an IT job description. Return canonical, "
    "well-known skill names (e.g. 'React', 'Spring Boot', 'PostgreSQL', "
    "'Kubernetes', 'CI/CD'). Normalise synonyms to one canonical form "
    "(e.g. 'ReactJS'/'React.js' -> 'React'). Do not invent skills that are not "
    "implied by the text. Ignore soft-fluff and company perks.\n"
    'Respond ONLY as JSON: {"skills": ["Skill A", "Skill B"]}.'
)


def extract_skills(description: str) -> Optional[List[str]]:
    """
    Extract a list of skills from one job description using the LLM.
    Returns None when AI is disabled or the call fails, so the caller can fall
    back to keyword matching.
    """
    if not description or not description.strip():
        return []
    result = complete_json(_SKILL_SYSTEM_PROMPT, description)
    if result is None:
        return None
    skills = result.get("skills", [])
    if not isinstance(skills, list):
        return None
    # Keep only non-empty strings, trimmed and de-duplicated (case-insensitive).
    seen = set()
    cleaned: List[str] = []
    for skill in skills:
        if not isinstance(skill, str):
            continue
        name = skill.strip()
        if name and name.lower() not in seen:
            seen.add(name.lower())
            cleaned.append(name)
    return cleaned

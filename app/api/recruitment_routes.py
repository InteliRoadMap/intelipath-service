from fastapi import APIRouter, Depends, HTTPException
from app.api.security import verify_api_key
from app.config.config import settings
from app.scrapers.parsers.topcv_parser import parse_topcv_jobs

router = APIRouter(prefix="/api/v1/scraper", tags=["scraper"], dependencies=[Depends(verify_api_key)])

@router.get(
    "/scrape/topcv/{limit}",
    status_code=200,
    summary="Start TopCV Scraper",
    description=f"Triggers the web scraper for TopCV. `limit` must be a positive integer, capped at {settings.max_scrape_limit} job posts per request."
)
def start_topcv_scrape(limit: int):
    if limit <= 0:
        raise HTTPException(status_code=400, detail="'limit' must be a positive integer.")
    if limit > settings.max_scrape_limit:
        raise HTTPException(status_code=400, detail=f"'limit' must not exceed {settings.max_scrape_limit}.")

    # Runs synchronously (FastAPI executes sync `def` routes in a worker threadpool,
    # so this does not block the event loop) and returns the scraped data without saving to DB
    return parse_topcv_jobs(limiter=limit)

from fastapi import APIRouter, HTTPException, Query
from scrapers.parsers.topcv_parser import parse_topcv_jobs

router = APIRouter(prefix="/api/v1/scraper", tags=["scraper"])

@router.get(
    "/scrape/topcv/{limit}", 
    status_code=200,
    summary="Start TopCV Scraper",
    description="Triggers the web scraper for TopCV. Pass a `limit` parameter to restrict the number of job posts fetched. Enter `0` or negative numbers for no limit."
)
def start_topcv_scrape(limit: str):
    # Validate input type
    if not limit.isdigit() and not (limit.startswith('-') and limit[1:].isdigit()):
        raise HTTPException(status_code=400, detail="Invalid type: 'limit' must be an integer.")
    
    limit_int = int(limit)
    # Runs synchronously and returns the scraped data without saving to DB
    return parse_topcv_jobs(limiter=limit_int)

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.security import verify_api_key
from app.config.config import settings
from app.scrapers.parsers.topcv_parser import parse_topcv_jobs
from app.scrapers.processor import process_unprocessed_data
from app.db.database import get_db, engine
from app.db.models import Base, ProcessedCompany, ProcessedRecruitment, RecruitmentPost

# Ensure tables exist for local testing
Base.metadata.create_all(bind=engine)

router = APIRouter(prefix="/api/v1/scraper", tags=["scraper"], dependencies=[Depends(verify_api_key)])

@router.get(
    "/scrape/topcv/{limit}",
    status_code=200,
    summary="Start TopCV Scraper",
    description=f"Triggers the web scraper for TopCV. `limit` must be a positive integer, capped at {settings.max_scrape_limit} job posts per request."
)
def start_topcv_scrape(limit: int, db: Session = Depends(get_db)):
    if limit <= 0:
        raise HTTPException(status_code=400, detail="'limit' must be a positive integer.")
    if limit > settings.max_scrape_limit:
        raise HTTPException(status_code=400, detail=f"'limit' must not exceed {settings.max_scrape_limit}.")

    # 1. Scrape and save raw data to DB
    parse_topcv_jobs(limiter=limit, db=db)
    
    # 2. Process AI summarization
    process_unprocessed_data(db=db)
    
    # 3. Fetch processed records
    processed_companies = db.query(ProcessedCompany).all()
    processed_recruitments = db.query(ProcessedRecruitment).all()
    recruitment_posts = db.query(RecruitmentPost).all()
    
    def to_dict(obj):
        d = {k: v for k, v in obj.__dict__.items() if not k.startswith('_')}
        # serialize UUID and Date to string if needed, FastAPI usually handles this,
        # but to be perfectly safe with dictionary conversion:
        if 'post_id' in d and hasattr(d['post_id'], '__str__'):
            d['post_id'] = str(d['post_id'])
        if 'expire_at' in d and hasattr(d['expire_at'], '__str__'):
            d['expire_at'] = str(d['expire_at'])
        if 'application_deadline' in d and hasattr(d['application_deadline'], '__str__'):
            d['application_deadline'] = str(d['application_deadline'])
        return d
        
    return {
        "processed_companies": [to_dict(c) for c in processed_companies],
        "processed_recruitments": [to_dict(r) for r in processed_recruitments],
        "recruitment_posts": [to_dict(p) for p in recruitment_posts]
    }

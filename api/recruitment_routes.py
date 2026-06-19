from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..services import scraper_service
from ..schemas import RecruitmentPostResponse, CompanyResponse, RecruitmentResponse

router = APIRouter(prefix="/api/v1/scraper", tags=["scraper"])

@router.get("/recruitment-posts", response_model=RecruitmentPostResponse)
def get_recruitment_posts(db: Session = Depends(get_db)):
    return scraper_service.get_recruitment_posts(db)

@router.get("/company/{company_id}", response_model=CompanyResponse)
def get_company_info(company_id: str, db: Session = Depends(get_db)):
    return scraper_service.get_company_infos(db, company_id)

@router.get("/recruitment/{recruitment_id}", response_model=RecruitmentResponse)
def get_recruitment_info(recruitment_id: str, db: Session = Depends(get_db)):
    return scraper_service.get_recruitment_infos(db, recruitment_id)

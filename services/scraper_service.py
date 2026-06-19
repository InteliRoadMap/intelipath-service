from fastapi import HTTPException
from sqlalchemy.orm import Session
from ..models import Company, Recruitment, RecruitmentPost
from ..schemas import RecruitmentPostResponse, CompanyResponse, RecruitmentResponse
import uuid

def get_recruitment_posts(db: Session):
    posts = db.query(RecruitmentPost).all()
    if not posts:
        raise HTTPException(status_code=404, detail="No recruitment posts found")
        
    post_details = {}
    for post in posts:
        company = post.company
        recruitment = post.recruitment
        
        detail = []
        if company:
            detail.extend([company.company_id, company.logo, company.name])
        else:
            detail.extend([None, None, None])
            
        if recruitment:
            detail.extend([
                recruitment.recruitment_id,
                recruitment.title,
                recruitment.salary,
                recruitment.location,
                recruitment.experience,
                recruitment.application_deadline
            ])
        else:
            detail.extend([None, None, None, None, None, None])
            
        post_details[post.post_id] = detail
        
    return RecruitmentPostResponse(post_details=post_details)

def get_company_infos(db: Session, company_id: str):
    company = db.query(Company).filter(Company.company_id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
        
    return CompanyResponse(
        companyId=company.company_id,
        companyLink=company.company_link,
        name=company.name,
        logo=company.logo,
        introductions=company.introduction,
        infos=company.info,
        contacts=company.contact
    )

def get_recruitment_infos(db: Session, recruitment_id: str):
    recruitment = db.query(Recruitment).filter(Recruitment.recruitment_id == recruitment_id).first()
    if not recruitment:
        raise HTTPException(status_code=404, detail="Recruitment not found")
        
    return RecruitmentResponse(
        topCvRecruitmentId=recruitment.recruitment_id,
        recruitmentLink=recruitment.recruitment_link,
        title=recruitment.title,
        salary=recruitment.salary,
        location=recruitment.location,
        experience=recruitment.experience,
        applicationDeadline=recruitment.application_deadline,
        tags=recruitment.tags,
        descriptions=recruitment.descriptions,
        generalInfos=recruitment.general_infos,
        relatedTags=recruitment.related_tags
    )

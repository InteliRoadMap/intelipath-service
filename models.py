import uuid
from sqlalchemy import Column, String, Text, Date, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import JSONB, UUID
from .database import Base

class Company(Base):
    __tablename__ = "companies"

    company_id = Column(String, primary_key=True, index=True)
    company_link = Column(Text)
    logo = Column(Text)
    name = Column(Text)
    introduction = Column(JSONB)
    info = Column(JSONB)
    contact = Column(JSONB)

    recruitment_posts = relationship("RecruitmentPost", back_populates="company", cascade="all, delete-orphan")

class Recruitment(Base):
    __tablename__ = "recruitments"

    recruitment_id = Column(String, primary_key=True, index=True)
    recruitment_link = Column(Text)
    title = Column(Text)
    salary = Column(Text)
    location = Column(Text)
    experience = Column(Text)
    application_deadline = Column(Date)
    tags = Column(JSONB)
    descriptions = Column(JSONB)
    general_infos = Column(JSONB)
    related_tags = Column(JSONB)

    recruitment_posts = relationship("RecruitmentPost", back_populates="recruitment", cascade="all, delete-orphan")

class RecruitmentPost(Base):
    __tablename__ = "recruitment_posts"

    post_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(String, ForeignKey("companies.company_id", name="fk_rp_company"), nullable=False)
    recruitment_id = Column(String, ForeignKey("recruitments.recruitment_id", name="fk_rp_recruitment"), nullable=False)
    create_at = Column(DateTime)
    expire_at = Column(Date)

    company = relationship("Company", back_populates="recruitment_posts")
    recruitment = relationship("Recruitment", back_populates="recruitment_posts")

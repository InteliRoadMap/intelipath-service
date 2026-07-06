import logging
from sqlalchemy.orm import Session
from litellm import completion
from app.config.config import settings
from app.db.models import Company, Recruitment, ProcessedCompany, ProcessedRecruitment

logger = logging.getLogger(__name__)

def summarize_text(prompt: str) -> str | None:
    try:
        if not settings.llm_api_key:
            raise ValueError("AI API key (LLM_API_KEY) is missing.")
            
        response = completion(
            model=settings.llm_model,
            messages=[{"role": "user", "content": prompt}],
            api_key=settings.llm_api_key,
            api_base=settings.llm_base_url if settings.llm_base_url else None
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.warning(f"Online AI failed ({e}). Falling back to local AI ({settings.local_ai_model}).")
        try:
            response = completion(
                model=settings.local_ai_model,
                messages=[{"role": "user", "content": prompt}],
                api_base=settings.local_ai_api_base
            )
            return response.choices[0].message.content
        except Exception as local_e:
            logger.error(f"Local AI also failed: {local_e}")
            return None

def process_unprocessed_data(db: Session):
    logger.info("Starting AI processing for unprocessed data.")
    
    # Process Companies
    unprocessed_companies = db.query(Company).outerjoin(
        ProcessedCompany, Company.company_id == ProcessedCompany.company_id
    ).filter(ProcessedCompany.company_id == None).all()

    for company in unprocessed_companies:
        logger.info(f"Processing company: {company.company_id}")
        signatures = {
            "link": str(company.company_link or ""),
            "logo": str(company.logo or ""),
            "name": str(company.name or "")
        }
        
        infos = {}
        if company.info or company.contact:
            prompt = f"Please summarize the following company information. Return ONLY a valid JSON object with keys 'info' and 'contact', where the values are the summarized strings.\n\nInfo:\n{company.info}\n\nContact:\n{company.contact}"
            summary_json_str = summarize_text(prompt)
            if summary_json_str:
                try:
                    import json
                    clean_str = summary_json_str.strip().strip('`')
                    if clean_str.lower().startswith('json\n'):
                        clean_str = clean_str[5:]
                    infos = json.loads(clean_str)
                    
                    # Ensure all values are strings
                    infos = {k: str(v) for k, v in infos.items()}
                except Exception as e:
                    logger.error(f"Failed to parse JSON from AI for company {company.company_id}: {e}")
                    infos = {"info": summary_json_str, "contact": ""}
            else:
                infos = {"info": "", "contact": ""}
        
        processed_comp = ProcessedCompany(
            company_id=company.company_id,
            signatures=signatures,
            infos=infos
        )
        db.add(processed_comp)
        db.commit()

    # Process Recruitments
    unprocessed_recruitments = db.query(Recruitment).outerjoin(
        ProcessedRecruitment, Recruitment.recruitment_id == ProcessedRecruitment.recruitment_id
    ).filter(ProcessedRecruitment.recruitment_id == None).all()

    for rec in unprocessed_recruitments:
        logger.info(f"Processing recruitment: {rec.recruitment_id}")
        recruitment_infos = {
            "link": str(rec.recruitment_link or ""),
            "title": str(rec.title or ""),
            "salary": str(rec.salary or ""),
            "location": str(rec.location or ""),
            "experience": str(rec.experience or "")
        }
        
        descriptions = {}
        if rec.tags or rec.descriptions or rec.general_infos or rec.related_tags:
            prompt = f"Please summarize the following job sections. Return ONLY a valid JSON object with keys 'tags', 'descriptions', 'general_infos', and 'related_tags'. The values must be concise summarized strings for each section.\n\nTags:\n{rec.tags}\n\nDescriptions:\n{rec.descriptions}\n\nGeneral Info:\n{rec.general_infos}\n\nRelated Tags:\n{rec.related_tags}"
            summary_json_str = summarize_text(prompt)
            if summary_json_str:
                try:
                    import json
                    clean_str = summary_json_str.strip().strip('`')
                    if clean_str.lower().startswith('json\n'):
                        clean_str = clean_str[5:]
                    descriptions = json.loads(clean_str)
                    
                    # Ensure all values are strings
                    descriptions = {k: str(v) for k, v in descriptions.items()}
                except Exception as e:
                    logger.error(f"Failed to parse JSON from AI for recruitment {rec.recruitment_id}: {e}")
                    descriptions = {"descriptions": summary_json_str, "tags": "", "general_infos": "", "related_tags": ""}
            else:
                descriptions = {"descriptions": "", "tags": "", "general_infos": "", "related_tags": ""}

        processed_rec = ProcessedRecruitment(
            recruitment_id=rec.recruitment_id,
            recruitment_infos=recruitment_infos,
            descriptions=descriptions,
            application_deadline=rec.application_deadline
        )
        db.add(processed_rec)
        db.commit()
        
    logger.info("AI processing complete.")

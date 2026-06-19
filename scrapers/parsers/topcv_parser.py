from ...models import Company, Recruitment, RecruitmentPost
from ...database import SessionLocal
from ..engines.curl_engine import CurlEngine
from ...config import settings
import logging
import re
import time
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

def convert_to_eng(text: str) -> str:
    text = text.strip()
    mapping = {
        "Năm thành lập": "Year Of Establishment",
        "Quy mô": "Scale",
        "Độ tuổi trung bình": "Average Age",
        "Lĩnh vực hoạt động": "Field Of Activity",
        "Lĩnh vực chính": "Main Field",
        "Yêu cầu": "Requirements",
        "Quyền lợi": "Benefits",
        "Chuyên môn": "Specialize",
        "Thu nhập": "Salary",
        "Mô tả": "Job Description",
        "Địa điểm": "Location",
        "Thời gian": "Work Time",
        "Cấp bậc": "Rank",
        "Học vấn": "Education",
        "Số lượng": "Hiring",
        "Hình thức": "Form of work",
        "Nghề liên quan": "Related Jobs",
        "Kỹ năng cần có": "Skills required",
        "Kỹ năng nên có": "Should-have Skills",
        "Loại hình": "Type of work",
        "theo khu vực": "Find Jobs By Region",
        "địa giới trước sáp nhập": "Find Jobs By Pre-merger Boundary",
        "địa giới sau sáp nhập": "Find Jobs By Post-merger Boundary"
    }
    for vn, en in mapping.items():
        if vn in text:
            return en
    return text

def get_descriptions(items, results=None):
    if results is None:
        results = []
        
    for item in items:
        if item.name == "br":
            continue
            
        children = [c for c in item.children if c.name is not None]
        if len(children) > 1 and len(item.find_all("br")) <= 1:
            get_descriptions(children, results)
        else:
            text = item.get_text(separator="\n").strip()
            if text:
                results.append(text)
    return results

def get_company_detail(db, company_link: str, company_id: str):
    company = db.query(Company).filter(Company.company_id == company_id).first()
    if company:
        logger.info(f"Co.ID {company_id} existed. Skipping...")
        return company

    doc = CurlEngine.get_document(company_link)
    if not doc:
        return None

    logo_elem = doc.select_one(".company-logo img")
    company_logo = logo_elem["src"] if logo_elem else ""

    name_elem = doc.select_one(".company-name")
    company_name = name_elem.text.strip() if name_elem else ""

    intro_contents = doc.select(".intro-content")
    if not intro_contents:
        intro_contents = doc.select(".company-info .content")
    company_intro = get_descriptions(intro_contents)

    company_info = {}
    for info in doc.select(".box-info-company-general-item__info"):
        title_elem = info.select_one(".box-info-company-general-item__info--title")
        desc_elem = info.select_one(".box-info-company-general-item__info--desc")
        if title_elem and desc_elem:
            title = convert_to_eng(title_elem.text)
            if title == "Mã số thuế":
                continue
            company_info[title] = desc_elem.text.strip()

    contacts = doc.select(".info-line")
    if not contacts:
        contacts = doc.select(".company-info .box-body__address")
    company_contact = get_descriptions(contacts)

    company = Company(
        company_id=company_id,
        company_link=company_link,
        logo=company_logo,
        name=company_name,
        introduction=company_intro,
        info=company_info,
        contact=company_contact
    )
    db.add(company)
    db.commit()
    db.refresh(company)
    return company

def get_recruitment_detail(db, recruitment_link: str, recruitment_id: str):
    recruitment = db.query(Recruitment).filter(Recruitment.recruitment_id == recruitment_id).first()
    if recruitment:
        logger.info(f"RecID {recruitment_id} existed. Skipping...")
        return recruitment

    doc = CurlEngine.get_document(recruitment_link)
    if not doc:
        return None

    job_info = doc.select_one(".job-detail")
    premium = False
    simple = False

    if not job_info:
        job_info = doc.select_one(".premium-job-detail")
        if job_info:
            premium = True
        else:
            job_info = doc.select_one(".section-content-job-detail")
            if job_info:
                simple = True

    if not job_info:
        logger.error(f"Parsing format not implemented for {recruitment_link}")
        return None

    normal_custom = {
        "jobTitle": ".job-detail__info--title",
        "jobBasicInfos": ".job-detail__info--section",
        "applicationDeadline": ".job-detail__info--deadline-date",
        "jobTags": ".job-tags__group",
        "jobDescription": ".job-description__item",
        "jobGeneralInfo": ".box-general-group",
        "jobRelatedTags": ".box-category"
    }

    premium_custom = {
        "jobTitle": ".premium-job-basic-information__content--title",
        "jobBasicInfos": ".basic-information-item",
        "applicationDeadline": ".job-detail__info--deadline-date",
        "jobTags": ".job-tags__group",
        "jobDescription": ".premium-job-description__box",
        "jobGeneralInfo": ".premium-job-general-information__content--row",
        "jobRelatedTags": ".premium-job-related-tags__section"
    }

    simple_custom = {
        "jobHeader": ".box-header",
        "jobTags": ".job-tags__group",
        "jobLocation": ".box-address",
        "jobDescription": ".box-info",
        "jobRelatedTag1": ".box-career",
        "jobRelatedTag2": ".box-category-city",
        "jobGeneralInfo": ".box-general-group"
    }

    job_detail = simple_custom if simple else (premium_custom if premium else normal_custom)

    recruitment_title = ""
    recruitment_salary = ""
    recruitment_location = ""
    recruitment_experience = ""
    recruitment_deadline = datetime.now() + timedelta(days=30)

    if simple:
        header = job_info.select_one(job_detail["jobHeader"])
        if header:
            title_elem = header.select_one(".title")
            if title_elem: recruitment_title = title_elem.text.strip()
            
            salary_elem = header.select_one(".salary")
            if salary_elem: recruitment_salary = salary_elem.text.strip()
            
            deadline_elem = header.select_one(".deadline")
            if deadline_elem:
                day_txt = re.sub(r'\D+', '', deadline_elem.text)
                days = int(day_txt) if day_txt else 30
                recruitment_deadline = datetime.now() + timedelta(days=days)
    else:
        title_elem = job_info.select_one(job_detail["jobTitle"])
        if title_elem: recruitment_title = title_elem.text.strip()
        
        basic_infos = job_info.select(job_detail["jobBasicInfos"])
        recruitment_salary = basic_infos[0].text.strip() if len(basic_infos) > 0 else "N/A"
        recruitment_location = basic_infos[1].text.strip() if len(basic_infos) > 1 else "N/A"
        recruitment_experience = basic_infos[-1].text.strip() if len(basic_infos) > 2 else "N/A"
        
        deadline_elem = job_info.select_one(job_detail["applicationDeadline"])
        if deadline_elem and deadline_elem.text.strip():
            try:
                recruitment_deadline = datetime.strptime(deadline_elem.text.strip(), "%d/%m/%Y")
            except ValueError:
                pass

    recruitment_tag = {}
    for tag in job_info.select(job_detail["jobTags"]):
        children = tag.find_all(recursive=False)
        if len(children) >= 2:
            tag_name = convert_to_eng(children[0].text)
            tag_list = [item.text.strip() for item in children[1].find_all(recursive=True) if item.text.strip()]
            if tag_list:
                recruitment_tag[tag_name] = tag_list

    recruitment_description = {}
    descriptions = job_info.select(job_detail["jobDescription"])
    if simple and len(descriptions) > 0:
        descriptions.pop(0)
        descriptions.extend(job_info.select(job_detail["jobLocation"]))
    elif not simple and len(descriptions) > 0:
        descriptions.pop()

    for desc in descriptions:
        children = desc.find_all(recursive=False)
        if len(children) >= 2:
            desc_name = convert_to_eng(children[0].text)
            desc_lines = get_descriptions(children[1].find_all(recursive=False))
            recruitment_description[desc_name] = desc_lines

    recruitment_general_info = {}
    for info in job_info.select(job_detail["jobGeneralInfo"]):
        children = info.find_all(recursive=False)
        if len(children) >= 2:
            inner_children = children[1].find_all(recursive=False)
            for i in range(0, len(inner_children), 2):
                if i+1 < len(inner_children):
                    k = convert_to_eng(inner_children[i].text)
                    v = inner_children[i+1].text.strip()
                    recruitment_general_info[k] = v

    recruitment_related_tag = {}
    related_tags = []
    if simple:
        related_tags.extend(job_info.select(job_detail["jobRelatedTag1"]))
        related_tags.extend(job_info.select(job_detail["jobRelatedTag2"]))
    else:
        related_tags.extend(job_info.select(job_detail["jobRelatedTags"]))

    for related_tag in related_tags:
        children = related_tag.find_all(recursive=False)
        if len(children) >= 2:
            tag_name = convert_to_eng(children[0].text)
            tag_list = [t.text.strip() for t in children[1].find_all(recursive=False)]
            recruitment_related_tag[tag_name] = tag_list

    recruitment = Recruitment(
        recruitment_id=recruitment_id,
        recruitment_link=recruitment_link,
        title=recruitment_title,
        salary=recruitment_salary,
        location=recruitment_location,
        experience=recruitment_experience,
        application_deadline=recruitment_deadline.date(),
        tags=recruitment_tag,
        descriptions=recruitment_description,
        general_infos=recruitment_general_info,
        related_tags=recruitment_related_tag
    )
    db.add(recruitment)
    db.commit()
    db.refresh(recruitment)
    return recruitment

def parse_topcv_jobs():
    logger.info("Starting TopCv Jobs Scraper")
    limiter = 20
    limit_on = limiter > 0

    total_page = 1
    current_page = 1
    count = 0
    
    with SessionLocal() as db:
        while current_page <= total_page:
            url = f"{settings.topcv_target}?sort=new&page={current_page}"
            logger.info(f"Parsing TopCv Jobs {url}")
            
            doc = CurlEngine.get_document(url)
            if not doc:
                break
                
            paginate_text = doc.select_one("#job-listing-paginate-text")
            if not paginate_text:
                logger.warning("Could not find pagination text.")
                break
                
            m = re.search(r'/\s*(\d+)', paginate_text.text)
            if m:
                total_page = int(m.group(1))
                
            jobs = doc.select(".job-item-search-result")
            for job in jobs:
                if limit_on and count >= limiter:
                    logger.info("Reached Scraping Limiter. Stopping scrape.")
                    return
                
                time.sleep(settings.thread_sleep / 1000.0)
                count += 1
                logger.info(f"Scraping job No. {count}...")
                
                title_block = job.select_one(".title-block")
                if not title_block: continue
                
                company_elem = title_block.select_one(".company")
                if not company_elem: continue
                company_link = company_elem.get("href", "")
                
                m2 = re.search(r'(?:/|id=)(\d+)(?:\.html|&|$)', company_link)
                company_id = f"topcv.co{m2.group(1)}" if m2 else ""
                
                try:
                    company = get_company_detail(db, company_link, company_id)
                    
                    rec_elem = title_block.select_one(".title a")
                    recruitment_link = rec_elem.get("href", "")
                    recruitment_id = f"topcv.rec{job.get('data-job-id', '')}"
                    
                    recruitment = get_recruitment_detail(db, recruitment_link, recruitment_id)
                    
                    if company and recruitment:
                        exists = db.query(RecruitmentPost).filter(
                            RecruitmentPost.company_id == company.company_id,
                            RecruitmentPost.recruitment_id == recruitment.recruitment_id
                        ).first()
                        if not exists:
                            post = RecruitmentPost(
                                company=company,
                                recruitment=recruitment,
                                create_at=datetime.now(),
                                expire_at=recruitment.application_deadline
                            )
                            db.add(post)
                            db.commit()
                        else:
                            logger.info("Post already exists. Skipping...")
                            
                except Exception as e:
                    logger.error(f"Error scraping a job: {e}")
                    db.rollback()
                    
            current_page += 1

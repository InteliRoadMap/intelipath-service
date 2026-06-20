from fastapi import FastAPI
import uvicorn
from contextlib import asynccontextmanager
from apscheduler.schedulers.background import BackgroundScheduler
import logging

from api.recruitment_routes import router as recruitment_router
from database import engine, Base
from scrapers.parsers.topcv_parser import parse_topcv_jobs
from scrapers.parsers.linkedin_parser import parse_linkedin_jobs
from services.cleanup_service import cleanup_expired_posts

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)

# Initialize database
Base.metadata.create_all(bind=engine)

scheduler = BackgroundScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Setup scheduler
    scheduler.start()
    
    # In Spring Boot @EventListener(ApplicationReadyEvent.class) runs this on startup
    # We will trigger the job once on startup
    logger.info("Application ready. Running startup jobs...")
    try:
        from datetime import datetime
        # Run once immediately on startup
        scheduler.add_job(parse_topcv_jobs, next_run_time=datetime.now(), id="startup_scrape")

        # Run every Monday at 9:00 AM (same as Spring Boot: @Scheduled(cron = "0 0 9 * * Mon"))
        scheduler.add_job(
            parse_topcv_jobs,
            trigger="cron",
            day_of_week="mon",
            hour=9,
            minute=0,
            id="weekly_scrape",
            replace_existing=True
        )
        logger.info("Weekly scrape scheduled: every Monday at 9:00 AM")

        # Run daily at midnight to clean up expired posts
        scheduler.add_job(
            cleanup_expired_posts,
            trigger="cron",
            hour=0,
            minute=0,
            id="daily_cleanup",
            replace_existing=True
        )
        logger.info("Daily cleanup scheduled: every day at 00:00 AM")
    except Exception as e:
        logger.error(f"Failed to start startup job: {e}")
        
    yield
    
    scheduler.shutdown()

app = FastAPI(title="Job Scraper Service API", lifespan=lifespan)

app.include_router(recruitment_router)

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8084, reload=True)

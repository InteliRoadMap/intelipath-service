from fastapi import FastAPI
import uvicorn
from contextlib import asynccontextmanager
from apscheduler.schedulers.background import BackgroundScheduler
import logging

from api.recruitment_routes import router as recruitment_router
from database import engine, Base
from scrapers.parsers.topcv_parser import parse_topcv_jobs
from scrapers.parsers.linkedin_parser import parse_linkedin_jobs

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
        # Note: Running this synchronously will block the event loop startup.
        # For a real production app, consider running this in a background thread or using async.
        scheduler.add_job(parse_topcv_jobs, next_run_time=None) # Run immediately
    except Exception as e:
        logger.error(f"Failed to start startup job: {e}")
        
    yield
    
    scheduler.shutdown()

app = FastAPI(title="Job Scraper Service API", lifespan=lifespan)

app.include_router(recruitment_router)

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

from fastapi import FastAPI
from app.api.endpoints import extraction

app = FastAPI(
    title="Intelipath AI Service",
    description="Handling AI tasks like document extraction using MarkItDown.",
    version="1.0.0"
)

# Include Routers
app.include_router(extraction.router, prefix="/api", tags=["Extraction"])

@app.get("/")
async def root():
    return {"message": "Welcome to Intelipath AI Service API. Use /docs to view Swagger UI."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
import uvicorn
from contextlib import asynccontextmanager
from apscheduler.schedulers.background import BackgroundScheduler
import logging

from app.api import router as recruitment_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Application started.")
    yield

app = FastAPI(title="Job Scraper Service API", lifespan=lifespan)

app.include_router(recruitment_router)

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

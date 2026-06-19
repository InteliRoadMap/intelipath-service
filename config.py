import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    db_url: str = "jdbc:postgresql://localhost:5432/scraper"
    db_username: str = "postgres"
    db_password: str = "12345"
    
    thread_sleep: int = 2000
    
    topcv_target: str = "https://www.topcv.vn/viec-lam"
    linkedin_target: str = "https://vn.linkedin.com/jobs/search"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()

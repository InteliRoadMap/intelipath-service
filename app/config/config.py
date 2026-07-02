from pydantic_settings import BaseSettings, SettingsConfigDict

# Default values if Environment Variable cannot be found
class Settings(BaseSettings):
    thread_sleep: int = 500
    topcv_target: str = "https://www.topcv.vn/tim-viec-lam-cong-nghe-thong-tin-cr257"
    linkedin_target: str = "https://vn.linkedin.com/jobs"
    service_api_key: str = ""
    max_scrape_limit: int = 50

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()

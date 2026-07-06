from pydantic_settings import BaseSettings, SettingsConfigDict

# Default values if Environment Variable cannot be found
class Settings(BaseSettings):
    thread_sleep: int = 500
    topcv_target: str = "https://www.topcv.vn/tim-viec-lam-cong-nghe-thong-tin-cr257"
    linkedin_target: str = "https://vn.linkedin.com/jobs"
    service_api_key: str = ""
    max_scrape_limit: int = 50

    # LLM config (OpenAI-compatible). Leave llm_api_key empty to disable AI and
    # fall back to keyword matching. base_url lets you point at OpenAI, Gemini's
    # OpenAI-compatible endpoint, OpenRouter, a local model, etc.
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str = "https://api.openai.com/v1"

    local_ai_model: str = "ollama/llama3"
    local_ai_api_base: str = "http://localhost:11434"
    database_url: str = "postgresql://postgres:12345@localhost/Scraper"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()

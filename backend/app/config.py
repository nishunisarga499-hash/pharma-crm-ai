from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    groq_api_key: str = "your_groq_api_key_here"
    groq_model: str = "openai/gpt-oss-120b"
    database_url: str = "postgresql://crm_user:crm_password@localhost:5432/pharma_crm"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    class Config:
        env_file = ".env"

    @property
    def cors_origins_list(self):
        return [o.strip() for o in self.cors_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    return Settings()

from pydantic_settings import BaseSettings
from typing import List, Optional
import os


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://highlight_user:highlight_pass@localhost:5432/highlight_db"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # AI APIs
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    
    # Google APIs
    GOOGLE_SEARCH_CONSOLE_CREDENTIALS: Optional[str] = None
    GOOGLE_API_KEY: Optional[str] = None
    
    # External APIs
    SEMRUSH_API_KEY: Optional[str] = None
    AHREFS_API_KEY: Optional[str] = None
    
    # Application
    DEBUG: bool = True
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Highlight AI SEO Tool"
    
    # Pricing & Limits
    DEFAULT_PROMPT_LIMIT: int = 1000
    DEFAULT_CONTENT_LIMIT: int = 100
    ENTERPRISE_PROMPT_LIMIT: int = 10000
    ENTERPRISE_CONTENT_LIMIT: int = 1000
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
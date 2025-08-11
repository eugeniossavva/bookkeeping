from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    DATABASE_URL: str = Field(default="sqlite:///./bookkeeping.db")
    COMPANY_DEFAULT_CURRENCY: str = Field(default="EUR")

settings = Settings()

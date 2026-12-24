import os

from dotenv import load_dotenv
from pydantic import BaseModel

# Load local backend/.env before database, auth and provider modules read os.environ.
load_dotenv()


class Settings(BaseModel):
    app_name: str = "AI Support Intelligence"
    version: str = "0.9.0"
    environment: str = os.getenv("APP_ENV", "development")


settings = Settings()

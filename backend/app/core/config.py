from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = "AI Support Intelligence"
    version: str = "0.8.1"
    environment: str = "development"


settings = Settings()

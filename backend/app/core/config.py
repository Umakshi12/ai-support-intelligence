from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = "AI Support Intelligence"
    version: str = "0.7.0"
    environment: str = "development"


settings = Settings()

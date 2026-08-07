from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv(override=True)



class Settings(BaseSettings):
    BOT_TOKEN: str
    DB_URL: str = "sqlite+aiosqlite:///crm.db"

    ADMIN_PASSWORD: str = "admin123"
    TEACHER_PASSWORD: str = "teacher123"
    STUDENT_PASSWORD: str = "student123"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()


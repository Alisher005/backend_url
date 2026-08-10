import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv(override=True)


class Settings(BaseSettings):
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    DB_URL: str = os.getenv("DB_URL", "sqlite+aiosqlite:///crm.db")
    ADMIN_IDS_RAW: str = os.getenv("ADMIN_IDS", "")

    ADMIN_PASSWORD: str = "admin123"
    TEACHER_PASSWORD: str = "teacher123"
    STUDENT_PASSWORD: str = "student123"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def admin_ids(self) -> tuple[int, ...]:
        raw = self.ADMIN_IDS_RAW or os.getenv("ADMIN_IDS", "")
        if not raw:
            return ()
        return tuple(
            int(x.strip())
            for x in raw.replace(" ", "").split(",")
            if x.strip().isdigit()
        )

    def add_admin_id(self, telegram_id: int) -> None:
        """Automatically add a new admin Telegram ID to settings and .env file."""
        current = list(self.admin_ids)
        if telegram_id not in current:
            current.append(telegram_id)
            new_raw = ",".join(str(i) for i in current)
            self.ADMIN_IDS_RAW = new_raw
            os.environ["ADMIN_IDS"] = new_raw
            try:
                lines = []
                if os.path.exists(".env"):
                    with open(".env", "r", encoding="utf-8") as f:
                        lines = f.readlines()

                updated = False
                new_lines = []
                for line in lines:
                    if line.startswith("ADMIN_IDS="):
                        new_lines.append(f"ADMIN_IDS={new_raw}\n")
                        updated = True
                    else:
                        new_lines.append(line)

                if not updated:
                    new_lines.append(f"ADMIN_IDS={new_raw}\n")

                with open(".env", "w", encoding="utf-8") as f:
                    f.writelines(new_lines)
            except Exception:
                pass


settings = Settings()

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    database_url: str = ""

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # Allow both common dev ports; prevents CORS failures when one port is already occupied.
    # (CORSMiddleware uses allow_origins + allow_origin_regex in app/main.py)
    cors_origin: str = "http://localhost:5173"

    cors_origin_regex: str = r"http://localhost:\d+"



    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",

        env_prefix="",
        extra="ignore",
    )


settings = Settings()
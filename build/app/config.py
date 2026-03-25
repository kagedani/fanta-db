from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    db_host: str = Field(default="localhost")
    db_port: int = Field(default=5432)
    db_name: str = Field(default="fanta_db")
    db_user: str = Field(default="fanta_db_username")
    db_password: str = Field(default="fanta_db_password")

    # Fantacalcio.it credentials
    fanta_username: str = Field(default="")
    fanta_psw: str = Field(default="")

    # API security — endpoint privati
    api_key_private: str = Field(default="change-me-in-production")

    # CORS
    cors_origins: list[str] = Field(default=["http://localhost:4200"])

    # App
    app_name: str = Field(default="fanta-db")

    # Fantacalcio.it API config
    fantacalcio_endpoint: str = Field(default="https://www.fantacalcio.it")
    fantacalcio_login_path: str = Field(default="/api/v1/User/login")
    fantacalcio_logout_path: str = Field(default="/api/v1/User/logout")
    fantacalcio_download_path: str = Field(default="/api/v1/Excel/stats/{SEASON}/1")
    fantacalcio_download_config: dict[str, str] = Field(
        default={
            "2425": "19",
            "2324": "18",
            "2223": "17",
            "2122": "16",
            "2021": "15",
        }
    )

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


settings = Settings()

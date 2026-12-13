"""
Centralised configuration loaded from environment variables / .env file.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    #  Application 
    app_name: str = "Scan Info Tech"
    app_env: str = "production"
    debug: bool = False
    public_api_url: str = "http://localhost:3000/api"

    #  Database 
    database_url: str

    #  JWT 
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    #  Cloudinary 
    cloudinary_cloud_name: str
    cloudinary_api_key: str
    cloudinary_api_secret: str

    #  Mail 
    mail_username: str
    mail_password: str
    mail_from: str
    mail_from_name: str = "Scan Info Tech"
    mail_port: int = 587
    mail_server: str = "smtp.gmail.com"
    mail_starttls: bool = True
    mail_ssl_tls: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
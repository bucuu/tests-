from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # App
    app_name: str = "LinkedIn Post Agent"
    secret_key: str = "change-me-in-production"
    debug: bool = False

    # Database
    database_url: str = "sqlite:///./linkedin_agent.db"

    # LinkedIn OAuth 2.0
    linkedin_client_id: str = ""
    linkedin_client_secret: str = ""
    linkedin_redirect_uri: str = "http://localhost:8000/auth/callback"

    # Anthropic (Claude API)
    anthropic_api_key: str = ""

    # Fernet encryption key for token storage
    encryption_key: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

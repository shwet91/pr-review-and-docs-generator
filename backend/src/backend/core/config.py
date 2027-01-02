from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "PR Review and Docs Generator"
    log_level: str = "INFO"
    database_url: str | None = None
    better_auth_url: str = "http://localhost:3000"

    github_client_id: str = ""
    github_client_secret: str = ""
    github_private_key_path: str = ""
    github_app_slug: str = "pr-reviewer-and-doc-generator"


settings = Settings()

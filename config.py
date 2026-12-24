from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Awesome API"
    items_per_user: int = 50
    SUPABASE_PROJECT_ID: str = ""
    ALGORITHM: str = ""
    # Shared secret for server-to-server calls (the store's Stripe webhook).
    # Sent in the X-Internal-Key header. Empty disables secret auth.
    CONTRACT_HANDLER_SECRET: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

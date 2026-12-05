from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Awesome API"
    # Preferred: long-lived refresh token + app credentials (the SDK renews
    # the short-lived access token automatically).
    DROPBOX_REFRESH_TOKEN: str = ""
    DROPBOX_APP_KEY: str = ""
    DROPBOX_APP_SECRET: str = ""
    # Legacy fallback: a short-lived "sl." access token that expires after ~4h.
    DROPBOX_TOKEN: str = ""
    items_per_user: int = 50
    SUPABASE_PROJECT_ID: str = ""
    ALGORITHM: str = ""
    # Shared secret for server-to-server calls (the store's Stripe webhook).
    # Sent in the X-Internal-Key header. Empty disables secret auth.
    CONTRACT_HANDLER_SECRET: str = ""

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()

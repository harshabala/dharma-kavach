from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://kavach:kavach@localhost:5432/dharma_kavach"
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: str = "http://localhost:3000"
    object_storage_dir: str = "./data/objects"

    search_provider: str = ""
    search_api_key: str = ""
    llm_provider: str = ""
    llm_api_key: str = ""
    embedding_provider: str = ""
    embedding_api_key: str = ""
    browser_enabled: bool = False
    ocr_enabled: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


settings = Settings()

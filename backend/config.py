from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "ATLAS"
    environment: str = "development"
    debug: bool = True

    allowed_origins: List[str] = ["http://localhost:5173"]

    crawler_user_agent: str = "ATLASBot/0.1 (+https://example.com/atlas-bot)"
    crawler_max_concurrent_requests: int = 5
    crawler_request_timeout_seconds: int = 10
    crawler_respect_robots_txt: bool = True

    index_storage_path: str = "./data/index"

    llm_provider: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    embedding_model_name: str = ""

    search_api_key: str = ""

    seed_urls_per_query: int = 8
    max_crawl_concurrency: int = 8
    ranking_semantic_weight: float = 0.4

    max_results_per_domain: int = 2
    crawl_pool_size: int = 16
    discovery_deadline_seconds: int = 12
    crawl_deadline_seconds: int = 10
    search_cache_ttl_seconds: int = 900

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()

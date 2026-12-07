from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    embedding_engine: str = "openai"
    chat_model: str = "gpt-4o-mini"
    router_model: str = "gpt-4o-mini"
    # Cosine similarity is 1 - distance. 0.0 drops only negative scores.
    retrieval_similarity_floor: float = 0.0
    rerank_enabled: bool = False
    history_turns: int = 6
    chunk_size: int = 500
    chunk_overlap: int = 100
    hybrid_search: bool = False
    retrieval_candidate_k: int = 20
    rrf_k: int = 60
    neighbor_expansion: bool = False
    mmr_lambda: float = 0.7


settings = Settings()
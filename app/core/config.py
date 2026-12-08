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
    # Cheap model for greetings, small talk, and off-topic declines.
    talk_model: str = "gpt-4o-mini"
    # Cosine similarity is 1 - distance. 0.0 drops only negative scores.
    retrieval_similarity_floor: float = 0.0
    rerank_enabled: bool = False
    history_turns: int = 6
    # Chat widget: keep a message scannable; 400 chars is a few short sentences.
    max_message_length: int = 400
    # Caps talk/decline length. Grounded answers use chat_model separately.
    max_output_tokens: int = 80
    # Off-topic decline ladder: 1 = examples, 2 = short, 3+ = one line.
    off_topic_brief_after: int = 2
    # Higher = more messages stay out_of_scope. Lower = more go to retrieval.
    scope_strictness: float = 0.4
    # Public embed: stop scrapers without blocking a shared office NAT.
    rate_limit_ip_per_minute: int = 40
    # One thread retrying on error should not burn the talk model.
    rate_limit_conversation_per_minute: int = 12
    chunk_size: int = 500
    chunk_overlap: int = 100
    hybrid_search: bool = True
    retrieval_candidate_k: int = 20
    rrf_k: int = 60
    neighbor_expansion: bool = False
    mmr_lambda: float = 0.7
    # Overview answers: first N chunks of each PROCESSED document, no vector search.
    overview_chunks_per_document: int = 3
    grounded_max_output_tokens: int = 500
    # First genuine miss creates a ticket. Raise to wait for repeated misses.
    ticket_after_misses: int = 1
    # 0 disables. If > 0, open tickets whose questions embed this close also merge.
    ticket_dedupe_similarity: float = 0.0


settings = Settings()
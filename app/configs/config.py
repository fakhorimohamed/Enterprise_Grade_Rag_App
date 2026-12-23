from re import S
from urllib.parse import quote, urlunsplit
from pydantic import Field , AliasChoices ,field_validator
from pydantic_settings import BaseSettings  , SettingsConfigDict

class Settings (BaseSettings) :
    
    """
    Load and validate environment variables from `.env`.

    - `extra="ignore"` lets `.env` keep legacy keys (`POSTGRES_URI`, `REDIS_URL`,
    old Groq keys, etc.) without failing startup.
    - Required fields raise a clear validation error at import time if missing.
    
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    #-------------------BACKEND URL ----------------#

    BACKEND_URL : str 
    
    #-------------------JINA API KEY (embeddings + reranker) -----------#
    JINA_API_KEY : str 
    JINA_RERANK_MODEL:str = "jina-reranker-v3"
    JINA_RERANK_URL:str = "https://api.jina.ai/v1/rerank"
    #---------------QROQ API key ---------------####
    
    GROQ_API_KEY :str 
    GROQ_FALLBACK_API_KEY : str 

    # --- NEON SERVERLESS POSTGRES (LangGraph checkpointer) ---
    NEON_DB_URL :str 
    
    #---------------Gemini API-Key ------------#
    GEMINI_API_KEY :str 
    #---------------Gemini API-Key for Guardrails ------------#
    GEMINI_API_KEY_GAR :str

    # --- LITELLM GATEWAY (Replaced Portkey) -----------------------------
    LITELLM_API_BASE: str = "http://localhost:4000"
    LITELLM_MASTER_KEY: str 
    # --- QDRANT VECTOR DB ---
    
    QDRANT_URL: str = Field(validation_alias=AliasChoices("QDRANT_URL", "QDRANT_CLUSTER_ENDPOINT"))
    QDRANT_CLUSTER_ENDPOINT: str = "https://bfedb5fe-294f-4631-8fe4-d347453614dd.sa-east-1-0.aws.cloud.qdrant.io" ,
    QDRANT_API_KEY: str | None = None
    QDRANT_COLLECTION: str = "enterprise_rag"

    # --- UPSTASH REDIS (rate limiting) ---
    UPSTASH_REDIS_REST_URL: str
    UPSTASH_REDIS_REST_TOKEN: str

    #--------securing the API with a key-------#
    RAG_API_KEY: str | None = Field(default=None, alias="RAG_API_KEY")
    RATE_LIMIT_PER_MINUTE: int = 20
    STRICT_STARTUP: bool = False

    # --- OBSERVABILITY ---
    
    LOGFIRE_TOKEN: str | None = None
    LOGFIRE_BASE_URL: str| None = None

    LANGSMITH_TRACING: str = "true"
    LANGSMITH_API_KEY: str | None = None
    LANGSMITH_PROJECT: str = "rag_scale_test"
    LANGSMITH_ENDPOINT: str = "https://api.smith.langchain.com"

    @field_validator("QDRANT_API_KEY", mode="before")
    @classmethod
    def _empty_qdrant_key_as_none(cls, v):
        """Treat empty QDRANT_API_KEY as unset so local Qdrant doesn't receive a blank header."""
        if v == "" or v is None:
            return None
        return v
    @property 
    def postgres_uri(self)-> str :
        """LangGraph Postgres checkpointer URI (Neon).
           Serverless Postgres closes idle connections, so append TCP keepalive
           options to keep the connection pool healthy between requests.
        """
        base =self.NEON_DB_URL.rstrip("/")
        keep_alive ="keepalives=1&keepalives_idle=30&keepalives_interval=10&keepalives_count=5"

        if "?" in base :
            return f"{base}&{keep_alive}"
        return f"{base}?{keep_alive}"

    @property
    def redis_url(self) -> str:
        """TLS Redis URL derived from Upstash REST credentials.

        Upstash exposes the same host for REST and TLS Redis. The REST token is
        used as the Redis password under the default username. The result is
        passed to `limits` for rate limiting and to the health checker.
        """
        host = self.UPSTASH_REDIS_REST_URL.replace("https://", "").rstrip("/")
        token = quote(self.UPSTASH_REDIS_REST_TOKEN, safe="")
        netloc = f"default:{token}@{host}"
        return urlunsplit(("rediss", netloc, "/0", "ssl_cert_reqs=required", ""))

# Singleton used across the app.
settings = Settings()
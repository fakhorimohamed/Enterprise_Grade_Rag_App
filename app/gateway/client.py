import logfire
from langchain_openai import ChatOpenAI
from openai import AsyncOpenAI, OpenAI

from app.configs.config import settings


class LiteLLMClient:
    """
    Manages connections to LLMs through the LiteLLM Proxy.
    Maintains the exact same API as the old PortkeyClient to prevent 
    breaking changes in the rest of the application.
    """

    def __init__(self, feature: str = "rag"):
        self.feature = feature
        # LiteLLM Proxy uses the master key for authentication
        self.api_key = settings.LITELLM_MASTER_KEY
        self.base_url = settings.LITELLM_API_BASE

    def _make_headers(self) -> dict:
        """
        Legacy method kept for compatibility. 
        LiteLLM proxy handles auth via the standard OpenAI 'api_key' parameter,
        so custom headers are no longer strictly required, but we return 
        a clean dict to prevent any legacy code from crashing.
        """
        return {
            "Authorization": f"Bearer {self.api_key}",
            "x-feature": self.feature,
        }

    def get_raw_client(self) -> OpenAI:
        """
        Factory function to create a raw OpenAI SDK client routed through LiteLLM.
        Use this for direct API calls where you need access to response headers.
        """ 
        return OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )

    def get_langchain_llm(self, model_name: str = "primary-model") -> ChatOpenAI:
        """
        Returns a LangChain-compatible ChatOpenAI instance routed through LiteLLM.
        
        Args:
            model_name: The virtual model name from your LiteLLM config.yaml 
                        (e.g., "primary-model" or "fallback-model").
        """
        return ChatOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            model=model_name,
            temperature=0.1,
        )

    def get_sync_client(self) -> OpenAI:
        """Returns a standard synchronous OpenAI SDK client routed through LiteLLM."""
        return OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )

    def get_async_client(self) -> AsyncOpenAI:
        """Returns an async OpenAI SDK client routed through LiteLLM."""
        return AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )

    @staticmethod
    def extract_cache_status(response) -> str:
        """
        Pull cache status from LiteLLM response headers.
        LiteLLM returns 'x-litellm-cache-hit': 'HIT' or 'MISS'
        """
        for attr in ("_raw_response", "_response", "_http_response", "headers"):
            raw = getattr(response, attr, None)
            if raw is not None:
                headers = getattr(raw, "headers", None)
                if headers is not None:
                    # LiteLLM uses 'x-litellm-cache-hit' instead of Portkey's header
                    status = headers.get("x-litellm-cache-hit", "")
                    if status:
                        return status.upper()
        return "MISS"


# Global instance for common use cases
# (We name it litellm_client, but you can alias it below if you don't want to change imports)
litellm_client = LiteLLMClient(feature="rag")

# ==============================================================================
# COMPATIBILITY ALIAS (Optional but recommended for zero-breakage)
# If you have files that still say `from ... import portkey_client`, 
# this line ensures they keep working without any changes.
# ==============================================================================
portkey_client = litellm_client 
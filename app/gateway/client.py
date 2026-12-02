import logfire
from langchain_openai import ChatOpenAI
from openai import AsyncOpenAI, OpenAI
from portkey_ai import PORTKEY_GATEWAY_URL, createHeaders

from app.configs.config import settings


class PortkeyClient:
    """
    Manages connections to LLMs through the Portkey Gateway. 
    Handles authentication, config routing, and provides 
    LangChain-compatible clients for the rest of the application.
    """

    def __init__(self, feature: str = "rag"):
        self.feature = feature
        self.api_key = settings.PORTKEY_API_KEY
        self.base_url = PORTKEY_GATEWAY_URL
        
        if not settings.PORTKEY_PRIMARY_CONFIG_ID:
            raise ValueError(
                "PORTKEY_PRIMARY_CONFIG_ID is not set in .env. "
                "Get the real pc-... ID from the Portkey dashboard."
            )
        self.config_id = settings.PORTKEY_PRIMARY_CONFIG_ID

    def _make_headers(self) -> dict:
        """Build Portkey headers with metadata for observability."""
        return createHeaders(
            api_key=self.api_key,
            config_id=self.config_id,
            metadata={
                "feature": self.feature,
                "_user": "rag-system",
                "environment": "production",
            },
        )

    def get_raw_client(self) -> OpenAI:
        """
        Factory function to create a raw OpenAI SDK client routed through Portkey.
        Use this for direct API calls where you need access to response headers (e.g., cache status).
        """ 
        return OpenAI(
            api_key=self.api_key,
            base_url=PORTKEY_GATEWAY_URL,
            default_headers=self._make_headers(),
        )

    def get_langchain_llm(self, model_name: str = "default-model") -> ChatOpenAI:
        """
        Returns a LangChain-compatible ChatOpenAI instance routed through Portkey.
        
        Args:
            model_name: The virtual model name. Defaults to 'default-model' 
                        to let the Portkey Config decide the actual provider/model.
        """
        return ChatOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            model=model_name,
            default_headers=self._make_headers(),
            temperature=0.1
        )

    def get_sync_client(self) -> OpenAI:
        """Returns a standard synchronous OpenAI SDK client routed through Portkey."""
        return OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            default_headers=self._make_headers(),
        )

    def get_async_client(self) -> AsyncOpenAI:
        """Returns an async OpenAI SDK client routed through Portkey."""
        return AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            default_headers=self._make_headers(),
        )

    @staticmethod
    def extract_cache_status(response) -> str:
        """
        Pull x-portkey-cache-status from the response headers.
        """
        for attr in ("_raw_response", "_response", "_http_response", "headers"):
            raw = getattr(response, attr, None)
            if raw is not None:
                headers = getattr(raw, "headers", None)
                if headers is not None:
                    status = headers.get("x-portkey-cache-status", "")
                    if status:
                        return status.upper()
        return "MISS"


# Global instances for common use cases
portkey_client = PortkeyClient(feature="rag")
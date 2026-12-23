from langchain_openai import ChatOpenAI
import logfire
from nemoguardrails import LLMRails, RailsConfig

from app.configs.config import settings
from app.guardrails.colang_rules import COLANG_CONTENT, RAIL_INDICATORS, YAML_CONTENT

_rails: LLMRails | None = None


def initialize_rails() -> None:
    """
    Build the NeMo LLMRails singleton at app startup.
    Routes Guardrails through LiteLLM for centralized routing (Gemini primary, Groq fallback).
    """
    global _rails

    # ✅ Use ChatOpenAI to talk to LiteLLM, not ChatGoogleGenerativeAI
    guard_llm = ChatOpenAI(
        model="primary-model",  # Matches the model_name in your LiteLLM config.yaml
        base_url=f"{settings.LITELLM_API_BASE}/v1",  # e.g., http://localhost:4000/v1
        api_key=settings.LITELLM_MASTER_KEY,         # Your LiteLLM master key
        temperature=0.0,
    )

    config = RailsConfig.from_content(
        colang_content=COLANG_CONTENT, 
        yaml_content=YAML_CONTENT
    )

    _rails = LLMRails(config, llm=guard_llm)
    logfire.info("NeMo Guardrails initialised (Routed via LiteLLM).")


def guard(message: str) -> tuple[bool, str | None]:
    """
    Run a user message through the NeMo rails gate.

    Returns:
        (True,  rail_response) — a rail fired; return this response immediately.
        (False, None)          — message is clean; proceed to LangGraph.
    """
    if _rails is None:
        logfire.warning("Guardrails not initialised — skipping gate.")
        return False, None

    with logfire.span("Guardrails Check"):
        result = _rails.generate(messages=[{"role": "user", "content": message}])

        # NeMo returns {'role': 'assistant', 'content': '...'} — extract text
        content = result.get("content", "") if isinstance(result, dict) else str(result)

        fired = any(indicator in content for indicator in RAIL_INDICATORS)

        if fired:
            logfire.info(f"Guardrails fired | query='{message[:80]}'")
            return True, content

        logfire.info("Guardrails passed.")
        return False, None
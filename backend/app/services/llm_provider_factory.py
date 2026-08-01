"""
LLM provider factory.

The host platform selects the AI engine/model and supplies the API key at runtime
(per request/session) -- this service never persists provider credentials.
Add new providers here as the client's supported list grows; callers only
ever depend on the LangChain `BaseChatModel` interface, not a specific
vendor SDK.
"""
from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel

from app.core.exceptions import UnsupportedProviderError
from app.schemas.runtime import RuntimeContext
from app.services.mock_chat_model import MockChatModel

SUPPORTED_ENGINES = {"openai", "azure_openai", "anthropic", "gemini", "groq", "mock"}


def build_chat_model(context: RuntimeContext, *, temperature: float = 0.0) -> BaseChatModel | MockChatModel:
    engine = context.ai_engine.lower()
    # Defensive normalization: the model id can arrive via a URL query param,
    # the CRM settings form, or a raw header -- none of those guarantee
    # trimmed input (e.g. a stray trailing space from copy-pasting a model
    # id out of a provider's own docs/UI), and providers like Gemini reject
    # a model string that isn't exactly right rather than trimming it
    # themselves.
    model_id = context.ai_model.strip()

    if engine == "mock":
        # Zero-cost, fully offline -- see mock_chat_model.py. Lets the whole
        # pipeline (schema-aware SQL generation, execution, answer
        # synthesis) be exercised without any LLM API key or network access.
        return MockChatModel()

    if engine == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=model_id, api_key=context.api_key, temperature=temperature)

    if engine == "azure_openai":
        from langchain_openai import AzureChatOpenAI

        return AzureChatOpenAI(
            azure_deployment=model_id, api_key=context.api_key, temperature=temperature
        )

    if engine == "anthropic":
        try:
            from langchain_anthropic import ChatAnthropic
        except ImportError as exc:  # optional dependency
            raise UnsupportedProviderError(
                "Anthropic provider selected but langchain-anthropic is not installed."
            ) from exc
        return ChatAnthropic(model=model_id, api_key=context.api_key, temperature=temperature)

    if engine == "gemini":
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError as exc:  # optional dependency
            raise UnsupportedProviderError(
                "Gemini provider selected but langchain-google-genai is not installed."
            ) from exc
        # Accept either "gemini-2.5-flash" or the "models/gemini-2.5-flash"
        # form shown in Google's own docs/AI Studio UI -- ChatGoogleGenerativeAI
        # only auto-prepends "models/" when it's missing, it doesn't strip a
        # duplicate, so normalize down to the bare id ourselves first.
        if model_id.startswith("models/"):
            model_id = model_id[len("models/") :]
        return ChatGoogleGenerativeAI(
            model=model_id, google_api_key=context.api_key, temperature=temperature
        )

    if engine == "groq":
        try:
            from langchain_groq import ChatGroq
        except ImportError as exc:  # optional dependency
            raise UnsupportedProviderError(
                "Groq provider selected but langchain-groq is not installed."
            ) from exc
        return ChatGroq(model=model_id, api_key=context.api_key, temperature=temperature)

    raise UnsupportedProviderError(
        f"AI engine '{context.ai_engine}' is not in the supported set: {sorted(SUPPORTED_ENGINES)}"
    )

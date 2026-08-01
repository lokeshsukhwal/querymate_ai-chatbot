"""
Unit tests for the provider factory's engine dispatch.

Only the mock/unsupported-engine paths are exercised here -- routing to a
real provider (OpenAI/Azure/Anthropic/Gemini) needs a live API key and the
provider's SDK, which isn't something a unit test should depend on. This
just confirms new engines are actually wired into SUPPORTED_ENGINES and
that build_chat_model() dispatches (or rejects) engines correctly.
"""
import pytest

from app.core.exceptions import UnsupportedProviderError
from app.schemas.runtime import RuntimeContext
from app.services.llm_provider_factory import SUPPORTED_ENGINES, build_chat_model
from app.services.mock_chat_model import MockChatModel


def _context(engine: str, *, model: str = "some-model") -> RuntimeContext:
    return RuntimeContext(
        customer_id="demo-customer",
        session_token="trusted-session-token",
        user_id="user-1",
        ai_engine=engine,
        ai_model=model,
        api_key="some-key",
        allowed_tables=["customers"],
    )


def test_gemini_is_a_supported_engine():
    assert "gemini" in SUPPORTED_ENGINES


def test_mock_engine_still_returns_mock_model():
    model = build_chat_model(_context("mock"))
    assert isinstance(model, MockChatModel)


def test_unknown_engine_raises_and_lists_gemini_in_supported_set():
    with pytest.raises(UnsupportedProviderError) as excinfo:
        build_chat_model(_context("not-a-real-engine"))
    assert "gemini" in str(excinfo.value)


def test_gemini_engine_without_optional_package_raises_clear_error():
    # In this repo's default install, langchain-google-genai is an optional
    # dependency (see requirements.txt) -- if it's not installed, selecting
    # aiEngine=gemini should fail with a clear, actionable message rather
    # than a raw ImportError/ModuleNotFoundError.
    try:
        import langchain_google_genai  # noqa: F401

        pytest.skip("langchain-google-genai is installed in this environment; nothing to assert here")
    except ImportError:
        pass

    with pytest.raises(UnsupportedProviderError) as excinfo:
        build_chat_model(_context("gemini"))
    assert "langchain-google-genai" in str(excinfo.value)


@pytest.mark.parametrize(
    "raw_model",
    ["gemini-flash-latest", "  gemini-flash-latest  ", "models/gemini-flash-latest"],
)
def test_gemini_model_id_is_normalized_regardless_of_input_format(raw_model):
    """Regression test: a real run hit a 400 'unexpected model name format'
    from Gemini after a model id came through with stray whitespace, and
    Google's own docs/AI Studio UI show ids prefixed with "models/" which
    ChatGoogleGenerativeAI doesn't de-duplicate on its own. Whatever shape
    the id arrives in, the constructed client must end up with the exact
    same normalized model string."""
    pytest.importorskip("langchain_google_genai")
    model = build_chat_model(_context("gemini", model=raw_model))
    assert model.model == "models/gemini-flash-latest"


def test_groq_is_a_supported_engine():
    assert "groq" in SUPPORTED_ENGINES


def test_groq_engine_without_optional_package_raises_clear_error():
    # In this repo's default install, langchain-groq is an optional
    # dependency (see requirements.txt) -- if it's not installed, selecting
    # aiEngine=groq should fail with a clear, actionable message rather than
    # a raw ImportError/ModuleNotFoundError.
    try:
        import langchain_groq  # noqa: F401

        pytest.skip("langchain-groq is installed in this environment; nothing to assert here")
    except ImportError:
        pass

    with pytest.raises(UnsupportedProviderError) as excinfo:
        build_chat_model(_context("groq"))
    assert "langchain-groq" in str(excinfo.value)


def test_groq_model_id_is_trimmed():
    pytest.importorskip("langchain_groq")
    model = build_chat_model(_context("groq", model="  openai/gpt-oss-20b  "))
    assert model.model_name == "openai/gpt-oss-20b"

import os
from typing import Optional
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI


def get_llm(model_name: Optional[str] = None, temperature: float = 0):
    """
    Get an LLM instance based on environment configuration.

    Supports:
    - OpenAI (GPT-4o, GPT-4 Turbo, etc.)
    - Google Gemini (gemini-1.5-pro, gemini-1.5-flash, etc.)

    Args:
        model_name: Optional model name override
        temperature: Model temperature (default 0 for deterministic output)

    Returns:
        Configured LLM instance
    """
    provider = os.getenv("MODEL_PROVIDER", "openai").lower()

    if provider == "google":
        api_key = os.getenv("GOOGLE_API_KEY")
        model = model_name or os.getenv("GEMINI_MODEL", "gemini-1.5-pro")

        if not api_key:
            raise ValueError("GOOGLE_API_KEY environment variable is not set")

        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            temperature=temperature,
            convert_system_message_to_human=True
        )

    elif provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY")
        model = model_name or os.getenv("OPENAI_MODEL", "gpt-4o")

        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is not set")

        return ChatOpenAI(
            model=model,
            api_key=api_key,
            temperature=temperature
        )

    else:
        raise ValueError(f"Unknown MODEL_PROVIDER: {provider}. Use 'openai' or 'google'")

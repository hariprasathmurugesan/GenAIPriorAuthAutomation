from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from pa_prior_auth_poc.src.config.settings import (
    LLM_PROVIDER,
    OPENAI_API_KEY,
    AZURE_OPENAI_API_KEY,
    AZURE_OPENAI_ENDPOINT,
    AZURE_OPENAI_DEPLOYMENT,
    ANTHROPIC_API_KEY,
)

def get_llm():
    if LLM_PROVIDER == "openai":
        return ChatOpenAI(
            model="gpt-4o-mini",
            api_key=OPENAI_API_KEY,
            temperature=0.0,
        )

    if LLM_PROVIDER == "azure":
        return ChatOpenAI(
            model=AZURE_OPENAI_DEPLOYMENT,
            api_key=AZURE_OPENAI_API_KEY,
            base_url=f"{AZURE_OPENAI_ENDPOINT}openai/deployments/{AZURE_OPENAI_DEPLOYMENT}",
            temperature=0.0,
        )

    if LLM_PROVIDER == "anthropic":
        return ChatAnthropic(
            model="claude-3-5-sonnet-latest",
            api_key=ANTHROPIC_API_KEY,
            temperature=0.0,
        )

    raise ValueError(f"Unsupported LLM_PROVIDER: {LLM_PROVIDER}")

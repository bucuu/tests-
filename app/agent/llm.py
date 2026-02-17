from langchain_anthropic import ChatAnthropic

from app.config import settings


def get_llm() -> ChatAnthropic:
    return ChatAnthropic(
        model="claude-sonnet-4-5-20250929",
        anthropic_api_key=settings.anthropic_api_key,
        temperature=0.7,
        max_tokens=2048,
    )

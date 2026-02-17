from langchain_core.tools import tool

from app.agent.llm import get_llm
from app.agent.prompts import HASHTAG_TEMPLATE, POST_GENERATION_TEMPLATE, REFINE_TEMPLATE


@tool
def generate_linkedin_post(
    topic: str,
    tone: str = "professional",
    length: str = "medium",
    context: str = "",
) -> str:
    """Generate a LinkedIn post draft about the given topic.

    This tool ONLY generates text. It does NOT publish or save anything.

    Args:
        topic: The subject matter for the post.
        tone: Writing tone - professional, casual, thought-leadership, or storytelling.
        length: Post length - short (~100 words), medium (~200 words), or long (~300 words).
        context: Additional context or specific points to include.
    """
    llm = get_llm()
    prompt = POST_GENERATION_TEMPLATE.format(
        topic=topic, tone=tone, length=length, context=context
    )
    response = llm.invoke(prompt)
    return response.content


@tool
def refine_linkedin_post(original_post: str, instructions: str) -> str:
    """Refine an existing LinkedIn post based on user instructions.

    This tool ONLY refines text. It does NOT publish or save anything.

    Args:
        original_post: The current draft text to refine.
        instructions: What to change (e.g., 'make it shorter', 'add a call to action').
    """
    llm = get_llm()
    prompt = REFINE_TEMPLATE.format(
        original_post=original_post, instructions=instructions
    )
    response = llm.invoke(prompt)
    return response.content


@tool
def suggest_hashtags(post_content: str) -> str:
    """Suggest relevant LinkedIn hashtags for the given post content.

    Args:
        post_content: The post text to generate hashtags for.
    """
    llm = get_llm()
    prompt = HASHTAG_TEMPLATE.format(post_content=post_content)
    response = llm.invoke(prompt)
    return response.content

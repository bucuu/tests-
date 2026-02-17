from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from app.agent.llm import get_llm
from app.agent.prompts import SYSTEM_PROMPT
from app.agent.tools import generate_linkedin_post, refine_linkedin_post, suggest_hashtags


def create_content_agent() -> AgentExecutor:
    """Create a LangChain agent for LinkedIn content generation.

    The agent has NO tools for publishing, scheduling, or interacting
    with LinkedIn directly. It can ONLY generate and refine text.
    """
    llm = get_llm()
    tools = [generate_linkedin_post, refine_linkedin_post, suggest_hashtags]

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ]
    )

    agent = create_tool_calling_agent(llm, tools, prompt)
    return AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        max_iterations=5,
        handle_parsing_errors=True,
    )

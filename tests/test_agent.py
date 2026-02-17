"""Tests for the AI agent - verify it can ONLY generate text, never publish."""

from unittest.mock import MagicMock, patch

import pytest

from app.agent.tools import generate_linkedin_post, refine_linkedin_post, suggest_hashtags


class TestAgentTools:
    """Verify that agent tools only generate text and never interact with LinkedIn."""

    @patch("app.agent.tools.get_llm")
    def test_generate_post_returns_text(self, mock_get_llm):
        """generate_linkedin_post should return text content only."""
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content="Generated post about AI")
        mock_get_llm.return_value = mock_llm

        result = generate_linkedin_post.invoke({
            "topic": "AI in healthcare",
            "tone": "professional",
            "length": "medium",
            "context": "",
        })
        assert isinstance(result, str)
        assert len(result) > 0

    @patch("app.agent.tools.get_llm")
    def test_refine_post_returns_text(self, mock_get_llm):
        """refine_linkedin_post should return refined text only."""
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content="Refined post content")
        mock_get_llm.return_value = mock_llm

        result = refine_linkedin_post.invoke({
            "original_post": "Original draft",
            "instructions": "Make it shorter",
        })
        assert isinstance(result, str)
        assert len(result) > 0

    @patch("app.agent.tools.get_llm")
    def test_suggest_hashtags_returns_text(self, mock_get_llm):
        """suggest_hashtags should return hashtag text only."""
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(
            content="#AI\n#Healthcare\n#Innovation"
        )
        mock_get_llm.return_value = mock_llm

        result = suggest_hashtags.invoke({
            "post_content": "AI is transforming healthcare",
        })
        assert isinstance(result, str)
        assert "#" in result


class TestAgentSandbox:
    """Verify the agent has no access to LinkedIn publishing capabilities."""

    def test_agent_tools_have_no_publish_capability(self):
        """The agent's tools should NOT include any publishing or scheduling tool."""
        from app.agent.agent import create_content_agent

        with patch("app.agent.agent.get_llm") as mock_llm:
            mock_llm.return_value = MagicMock()
            # Monkey-patch to avoid actual API calls
            with patch("app.agent.agent.create_tool_calling_agent") as mock_create:
                mock_create.return_value = MagicMock()
                agent = create_content_agent()

        tool_names = [t.name for t in agent.tools]
        # Verify no publish/post/schedule tools exist
        dangerous_keywords = ["publish", "post_to", "schedule", "send", "upload"]
        for tool_name in tool_names:
            for keyword in dangerous_keywords:
                assert keyword not in tool_name.lower(), (
                    f"Agent has dangerous tool '{tool_name}' containing '{keyword}'"
                )

    def test_only_text_generation_tools_available(self):
        """The agent should only have text generation and refinement tools."""
        from app.agent.agent import create_content_agent

        with patch("app.agent.agent.get_llm") as mock_llm:
            mock_llm.return_value = MagicMock()
            with patch("app.agent.agent.create_tool_calling_agent") as mock_create:
                mock_create.return_value = MagicMock()
                agent = create_content_agent()

        tool_names = {t.name for t in agent.tools}
        expected_tools = {"generate_linkedin_post", "refine_linkedin_post", "suggest_hashtags"}
        assert tool_names == expected_tools

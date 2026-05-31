"""Pydantic schemas for Cresta MCP server."""

from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, Field


class ListConversationsInput(BaseModel):
    """Input schema for list_conversations tool."""

    model_config = {"extra": "forbid"}

    limit: Annotated[int, Field(ge=1, le=500, description="Maximum number of conversations to return")] = 50
    from_date: Annotated[Optional[str], Field(description="Filter conversations from this date (ISO 8601)")] = None
    agent_id: Annotated[Optional[str], Field(description="Filter by agent ID")] = None


class GetConversationInput(BaseModel):
    """Input schema for get_conversation tool."""

    model_config = {"extra": "forbid"}

    id: Annotated[str, Field(description="Conversation ID")] = Field(..., min_length=1)


class ListAgentsInput(BaseModel):
    """Input schema for list_agents tool."""

    model_config = {"extra": "forbid"}

    limit: Annotated[int, Field(ge=1, le=500, description="Maximum number of agents to return")] = 50


class GetAgentMetricsInput(BaseModel):
    """Input schema for get_agent_metrics tool."""

    model_config = {"extra": "forbid"}

    id: Annotated[str, Field(description="Agent ID")] = Field(..., min_length=1)
    from_date: Annotated[Optional[str], Field(description="Start date for metrics (ISO 8601)")] = None
    to_date: Annotated[Optional[str], Field(description="End date for metrics (ISO 8601)")] = None


class ListMomentsInput(BaseModel):
    """Input schema for list_moments tool."""

    model_config = {"extra": "forbid"}

    limit: Annotated[int, Field(ge=1, le=500, description="Maximum number of moments to return")] = 50
    moment_type: Annotated[Optional[str], Field(description="Filter by moment type (e.g., objection_raised, escalation)")] = None


class ListWorkflowsInput(BaseModel):
    """Input schema for list_workflows tool."""

    model_config = {"extra": "forbid"}
    pass


class GetAnalyticsSummaryInput(BaseModel):
    """Input schema for get_analytics_summary tool."""

    model_config = {"extra": "forbid"}

    from_date: Annotated[Optional[str], Field(description="Start date for analytics (ISO 8601)")] = None
    to_date: Annotated[Optional[str], Field(description="End date for analytics (ISO 8601)")] = None


class CreateCoachingItemInput(BaseModel):
    """Input schema for create_coaching_item tool."""

    model_config = {"extra": "forbid"}

    agent_id: Annotated[str, Field(description="Agent ID to assign coaching to")] = Field(..., min_length=1)
    title: Annotated[str, Field(description="Title for the coaching item")] = Field(..., min_length=1, max_length=500)
    notes: Annotated[Optional[str], Field(description="Optional notes for the coaching item")] = None
    due_date: Annotated[Optional[str], Field(description="Due date for the coaching item (ISO 8601)")] = None

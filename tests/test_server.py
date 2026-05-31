"""Smoke tests for cresta-mcp."""

import os
from unittest.mock import patch

import pytest

from cresta_mcp.schemas import (
    ListConversationsInput,
    GetConversationInput,
    ListAgentsInput,
    GetAgentMetricsInput,
    ListMomentsInput,
    ListWorkflowsInput,
    GetAnalyticsSummaryInput,
    CreateCoachingItemInput,
)
from cresta_mcp.server import _check_write_enabled, list_tools
from cresta_mcp.client import CrestaClient, CrestaAPIError


@pytest.fixture(autouse=True)
def clean_env():
    original = dict(os.environ)
    for key in list(os.environ.keys()):
        if key.startswith("CRESTA_"):
            del os.environ[key]
    yield
    os.environ.clear()
    os.environ.update(original)


@pytest.mark.asyncio
async def test_list_tools_registers_eight_tools():
    tools = await list_tools()
    names = {t.name for t in tools}
    assert names == {"list_conversations", "get_conversation", "list_agents", "get_agent_metrics", "list_moments", "list_workflows", "get_analytics_summary", "create_coaching_item"}


@pytest.mark.asyncio
async def test_all_tools_have_descriptions():
    for t in await list_tools():
        assert t.description and len(t.description) > 20


def test_list_conversations_default():
    inp = ListConversationsInput()
    assert inp.limit == 50


def test_get_conversation_valid():
    inp = GetConversationInput(id="conv-abc-123")
    assert inp.id == "conv-abc-123"


def test_list_agents_default():
    assert ListAgentsInput().limit == 50


def test_get_agent_metrics_minimal():
    inp = GetAgentMetricsInput(id="agent-99")
    assert inp.id == "agent-99"


def test_list_moments_default():
    inp = ListMomentsInput()
    assert inp.limit == 50


def test_list_moments_with_type_filter():
    inp = ListMomentsInput(moment_type="objection_raised")
    assert inp.moment_type == "objection_raised"


def test_list_workflows_empty():
    assert ListWorkflowsInput() is not None


def test_get_analytics_summary_empty():
    assert GetAnalyticsSummaryInput() is not None


def test_create_coaching_item_minimal():
    inp = CreateCoachingItemInput(agent_id="agent-1", title="Improve objection handling")
    assert inp.title == "Improve objection handling"


def test_create_coaching_item_rejects_empty_title():
    with pytest.raises(Exception):
        CreateCoachingItemInput(agent_id="agent-1", title="")


def test_write_gate_disabled_default():
    enabled, err = _check_write_enabled()
    assert enabled is False
    assert err == "write_disabled"


def test_write_gate_enables_with_env():
    with patch.dict(os.environ, {"CRESTA_ALLOW_WRITE": "true"}):
        enabled, err = _check_write_enabled()
        assert enabled is True
        assert err is None


def test_client_raises_if_api_key_missing():
    with patch.dict(os.environ, {}, clear=True):
        with pytest.raises(ValueError):
            CrestaClient()


def test_client_with_api_key():
    with patch.dict(os.environ, {"CRESTA_API_KEY": "test-key"}, clear=True):
        client = CrestaClient()
        assert client is not None


def test_cresta_api_error_carries_status_code():
    err = CrestaAPIError(status_code=403, message="forbidden")
    assert err.status_code == 403
    assert err.message == "forbidden"

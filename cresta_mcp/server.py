"""Cresta Contact Center AI MCP Server."""

import asyncio
import json
import os
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .client import CrestaClient, CrestaAPIError
from .schemas import (
    ListConversationsInput,
    GetConversationInput,
    ListAgentsInput,
    GetAgentMetricsInput,
    ListMomentsInput,
    ListWorkflowsInput,
    GetAnalyticsSummaryInput,
    CreateCoachingItemInput,
)


APP_NAME = "cresta-mcp"
server = Server(APP_NAME)


def _check_write_enabled() -> tuple[bool, str | None]:
    enabled = os.environ.get("CRESTA_ALLOW_WRITE", "false")
    if enabled.lower() != "true":
        return False, "write_disabled"
    return True, None


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(name="list_conversations", description="List conversations on the operator's Cresta account with optional date + agent filter. Standard read path for QA triage and analytics agents.", inputSchema={"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 500}, "from_date": {"type": "string"}, "agent_id": {"type": "string"}}, "required": []}),
        Tool(name="get_conversation", description="Get full transcript plus Cresta analytics overlay for a single conversation by id.", inputSchema={"type": "object", "properties": {"id": {"type": "string", "minLength": 1}}, "required": ["id"]}),
        Tool(name="list_agents", description="Inventory contact-center agents (humans on the operator's account, NOT AI agents). Used by an agent triaging team performance.", inputSchema={"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 500}}, "required": []}),
        Tool(name="get_agent_metrics", description="Read performance metrics for a single agent (CSAT, AHT, sentiment, hint-adoption) over a date range.", inputSchema={"type": "object", "properties": {"id": {"type": "string", "minLength": 1}, "from_date": {"type": "string"}, "to_date": {"type": "string"}}, "required": ["id"]}),
        Tool(name="list_moments", description="Inventory tagged conversation moments (Cresta's name for events like 'objection raised', 'escalation', 'compliance violation'). Used by an agent triaging quality.", inputSchema={"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 500}, "moment_type": {"type": "string"}}, "required": []}),
        Tool(name="list_workflows", description="Inventory configured AI workflows on the operator's Cresta account.", inputSchema={"type": "object", "properties": {}, "required": []}),
        Tool(name="get_analytics_summary", description="Read aggregate analytics across the operator's contact center over a date range.", inputSchema={"type": "object", "properties": {"from_date": {"type": "string"}, "to_date": {"type": "string"}}, "required": []}),
        Tool(name="create_coaching_item", description="Create a coaching assignment for an agent. Gated by CRESTA_ALLOW_WRITE=true because coaching items appear in a real human agent's queue immediately.", inputSchema={"type": "object", "properties": {"agent_id": {"type": "string", "minLength": 1}, "title": {"type": "string", "minLength": 1}, "notes": {"type": "string"}, "due_date": {"type": "string"}}, "required": ["agent_id", "title"]}),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    client = CrestaClient()
    try:
        if name == "list_conversations":
            validated = ListConversationsInput(**arguments)
            result = await client.list_conversations(limit=validated.limit, from_date=validated.from_date, agent_id=validated.agent_id)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "get_conversation":
            validated = GetConversationInput(**arguments)
            result = await client.get_conversation(conversation_id=validated.id)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "list_agents":
            validated = ListAgentsInput(**arguments)
            result = await client.list_agents(limit=validated.limit)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "get_agent_metrics":
            validated = GetAgentMetricsInput(**arguments)
            result = await client.get_agent_metrics(agent_id=validated.id, from_date=validated.from_date, to_date=validated.to_date)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "list_moments":
            validated = ListMomentsInput(**arguments)
            result = await client.list_moments(limit=validated.limit, moment_type=validated.moment_type)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "list_workflows":
            _ = ListWorkflowsInput(**arguments)
            result = await client.list_workflows()
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "get_analytics_summary":
            validated = GetAnalyticsSummaryInput(**arguments)
            result = await client.get_analytics_summary(from_date=validated.from_date, to_date=validated.to_date)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "create_coaching_item":
            enabled, error = _check_write_enabled()
            if not enabled:
                return [TextContent(type="text", text=json.dumps({"error": error, "message": "CRESTA_ALLOW_WRITE must be set to 'true' to enable coaching item creation."}))]
            validated = CreateCoachingItemInput(**arguments)
            result = await client.create_coaching_item(agent_id=validated.agent_id, title=validated.title, notes=validated.notes, due_date=validated.due_date)
            return [TextContent(type="text", text=json.dumps(result))]

        else:
            return [TextContent(type="text", text=json.dumps({"error": "unknown_tool", "name": name}))]

    except CrestaAPIError as e:
        return [TextContent(type="text", text=json.dumps({"error": "cresta_api_error", "status_code": e.status_code, "message": e.message}))]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": "internal_error", "message": str(e)}))]
    finally:
        await client.close()


async def main() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


def main_sync() -> None:
    asyncio.run(main())


if __name__ == "__main__":
    main_sync()

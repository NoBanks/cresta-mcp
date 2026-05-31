"""Cresta MCP Client - Async HTTP client for Cresta REST API."""

from __future__ import annotations

import os
from typing import Any

import httpx

__all__ = ["CrestaClient", "CrestaAPIError"]


class CrestaAPIError(Exception):
    """Raised when the Cresta API returns an error response."""

    def __init__(self, status_code: int, message: str, response_body: str | None = None):
        self.status_code = status_code
        self.message = message
        self.response_body = response_body
        super().__init__(f"Cresta API error ({status_code}): {message}")


class CrestaClient:
    """Async client for the Cresta REST API.

    Uses Bearer token authentication via the CRESTA_API_KEY environment variable.
    Base URL defaults to https://api.cresta.com/v1 but can be overridden via
    CRESTA_API_BASE environment variable.
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        """Initialize the Cresta client.

        Args:
            api_key: Cresta API key. Defaults to CRESTA_API_KEY env var.
            base_url: API base URL. Defaults to CRESTA_API_BASE env var or
                https://api.cresta.com/v1.
            timeout: Request timeout in seconds. Defaults to 60.
        """
        self._api_key = api_key or os.environ.get("CRESTA_API_KEY", "")
        if not self._api_key:
            raise ValueError("CRESTA_API_KEY is required")

        self._base_url = base_url or os.environ.get(
            "CRESTA_API_BASE", "https://api.cresta.com/v1"
        ).rstrip("/")

        self._timeout = timeout
        self._client: httpx.AsyncClient | None = None

    def _get_headers(self) -> dict[str, str]:
        """Return HTTP headers including Bearer auth."""
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Make an HTTP request to the Cresta API.

        Args:
            method: HTTP method (GET, POST, etc.).
            path: API path (e.g., "/conversations").
            params: Query string parameters.
            json: JSON request body.

        Returns:
            Parsed JSON response dict.

        Raises:
            CrestaAPIError: If the API returns an error status code.
        """
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                headers=self._get_headers(),
                timeout=self._timeout,
            )

        url = path if path.startswith("http") else path
        try:
            response = await self._client.request(
                method=method,
                url=url,
                params=params,
                json=json,
            )
        except httpx.TimeoutException as exc:
            raise CrestaAPIError(
                status_code=408,
                message=f"Request timed out after {self._timeout}s",
                response_body=str(exc),
            )
        except httpx.RequestError as exc:
            raise CrestaAPIError(
                status_code=0,
                message=f"Request failed: {exc}",
                response_body=None,
            )

        if not response.is_success:
            try:
                error_body = response.json()
                error_message = error_body.get("message", error_body.get("error", str(error_body)))
            except Exception:
                error_body = None
                error_message = response.text or "Unknown error"

            raise CrestaAPIError(
                status_code=response.status_code,
                message=error_message,
                response_body=response.text if error_body is None else None,
            )

        if response.text:
            return response.json()
        return {}

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    # -------------------------------------------------------------------------
    # Conversations
    # -------------------------------------------------------------------------

    async def list_conversations(
        self,
        limit: int = 50,
        from_date: str | None = None,
        agent_id: str | None = None,
    ) -> dict[str, Any]:
        """List conversations.

        Args:
            limit: Maximum number of conversations to return (default 50).
            from_date: Filter by start date (ISO 8601 format).
            agent_id: Filter by agent ID.

        Returns:
            API response containing conversations list.
        """
        params: dict[str, Any] = {"limit": limit}
        if from_date:
            params["from_date"] = from_date
        if agent_id:
            params["agent_id"] = agent_id

        return await self._request("GET", "/conversations", params=params)

    async def get_conversation(self, conversation_id: str) -> dict[str, Any]:
        """Get a single conversation with transcript and analytics.

        Args:
            conversation_id: The unique conversation ID.

        Returns:
            API response containing conversation details.
        """
        return await self._request("GET", f"/conversations/{conversation_id}")

    # -------------------------------------------------------------------------
    # Agents
    # -------------------------------------------------------------------------

    async def list_agents(self, limit: int = 50) -> dict[str, Any]:
        """List contact-center agents.

        Args:
            limit: Maximum number of agents to return (default 50).

        Returns:
            API response containing agents list.
        """
        return await self._request("GET", "/agents", params={"limit": limit})

    async def get_agent_metrics(
        self,
        agent_id: str,
        from_date: str | None = None,
        to_date: str | None = None,
    ) -> dict[str, Any]:
        """Get performance metrics for a specific agent.

        Args:
            agent_id: The unique agent ID.
            from_date: Start date for metrics period (ISO 8601 format).
            to_date: End date for metrics period (ISO 8601 format).

        Returns:
            API response containing agent metrics.
        """
        params: dict[str, Any] = {}
        if from_date:
            params["from_date"] = from_date
        if to_date:
            params["to_date"] = to_date

        return await self._request("GET", f"/agents/{agent_id}/metrics", params=params or None)

    # -------------------------------------------------------------------------
    # Moments
    # -------------------------------------------------------------------------

    async def list_moments(
        self,
        limit: int = 50,
        moment_type: str | None = None,
    ) -> dict[str, Any]:
        """List tagged conversation moments.

        Args:
            limit: Maximum number of moments to return (default 50).
            moment_type: Filter by moment type (e.g., "objection_raised").

        Returns:
            API response containing moments list.
        """
        params: dict[str, Any] = {"limit": limit}
        if moment_type:
            params["moment_type"] = moment_type

        return await self._request("GET", "/moments", params=params)

    # -------------------------------------------------------------------------
    # Workflows
    # -------------------------------------------------------------------------

    async def list_workflows(self) -> dict[str, Any]:
        """List configured AI workflows.

        Returns:
            API response containing workflows list.
        """
        return await self._request("GET", "/workflows")

    # -------------------------------------------------------------------------
    # Analytics
    # -------------------------------------------------------------------------

    async def get_analytics_summary(
        self,
        from_date: str | None = None,
        to_date: str | None = None,
    ) -> dict[str, Any]:
        """Get aggregate analytics summary.

        Args:
            from_date: Start date for analytics period (ISO 8601 format).
            to_date: End date for analytics period (ISO 8601 format).

        Returns:
            API response containing analytics summary.
        """
        params: dict[str, Any] = {}
        if from_date:
            params["from_date"] = from_date
        if to_date:
            params["to_date"] = to_date

        return await self._request("GET", "/analytics/summary", params=params or None)

    # -------------------------------------------------------------------------
    # Coaching
    # -------------------------------------------------------------------------

    async def create_coaching_item(
        self,
        agent_id: str,
        title: str,
        notes: str | None = None,
        due_date: str | None = None,
    ) -> dict[str, Any]:
        """Create a coaching assignment for an agent.

        Note: Requires CRESTA_ALLOW_WRITE=true environment variable.

        Args:
            agent_id: The agent to assign coaching to.
            title: Title of the coaching item.
            notes: Optional notes for the coaching item.
            due_date: Optional due date (ISO 8601 format).

        Returns:
            API response containing created coaching item.
        """
        body: dict[str, Any] = {"agent_id": agent_id, "title": title}
        if notes:
            body["notes"] = notes
        if due_date:
            body["due_date"] = due_date

        return await self._request("POST", "/coaching", json=body)

    # -------------------------------------------------------------------------
    # Context manager support
    # -------------------------------------------------------------------------

    async def __aenter__(self) -> "CrestaClient":
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Async context manager exit - closes the HTTP client."""
        await self.close()

"""Unit tests for the database service — RPC-based SQL execution."""

import sys
import os
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services.db_service import execute_sql, DatabaseExecutionError


class TestExecuteSQL:
    """Test the RPC-based SQL execution."""

    @pytest.mark.asyncio
    async def test_successful_query_returns_list(self):
        """A 200 response with JSON array should return list of dicts."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {"total_orders": 99440}
        ]

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)

        with patch("services.db_service.httpx.AsyncClient", return_value=mock_client):
            result = await execute_sql("SELECT COUNT(order_id) AS total_orders FROM orders LIMIT 100")

        assert result == [{"total_orders": 99440}]

    @pytest.mark.asyncio
    async def test_null_response_returns_empty_list(self):
        """A 200 response with null JSON should return empty list."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = None

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)

        with patch("services.db_service.httpx.AsyncClient", return_value=mock_client):
            result = await execute_sql("SELECT * FROM orders WHERE order_id = 'nonexistent' LIMIT 100")

        assert result == []

    @pytest.mark.asyncio
    async def test_400_raises_database_execution_error(self):
        """A 400 response should raise DatabaseExecutionError."""
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.text = "Bad request"

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)

        with patch("services.db_service.httpx.AsyncClient", return_value=mock_client):
            with pytest.raises(DatabaseExecutionError):
                await execute_sql("SELECT * FROM orders LIMIT 100")

    @pytest.mark.asyncio
    async def test_401_raises_runtime_error(self):
        """A 401 response should raise RuntimeError."""
        mock_response = MagicMock()
        mock_response.status_code = 401

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)

        with patch("services.db_service.httpx.AsyncClient", return_value=mock_client):
            with pytest.raises(RuntimeError, match="Database access denied"):
                await execute_sql("SELECT * FROM orders LIMIT 100")

    @pytest.mark.asyncio
    async def test_404_raises_runtime_error(self):
        """A 404 response should raise RuntimeError about missing function."""
        mock_response = MagicMock()
        mock_response.status_code = 404

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)

        with patch("services.db_service.httpx.AsyncClient", return_value=mock_client):
            with pytest.raises(RuntimeError, match="not found"):
                await execute_sql("SELECT * FROM orders LIMIT 100")

    @pytest.mark.asyncio
    async def test_multi_row_response(self):
        """Multi-row aggregated results should be returned correctly."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {"month": "2017-01-01T00:00:00+00:00", "total_orders": 832},
            {"month": "2017-02-01T00:00:00+00:00", "total_orders": 1783},
            {"month": "2017-03-01T00:00:00+00:00", "total_orders": 2715},
        ]

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)

        with patch("services.db_service.httpx.AsyncClient", return_value=mock_client):
            result = await execute_sql(
                "SELECT DATE_TRUNC('month', order_purchase_timestamp) AS month, COUNT(order_id) AS total_orders "
                "FROM orders GROUP BY month ORDER BY month LIMIT 100"
            )

        assert len(result) == 3
        assert result[0]["total_orders"] == 832

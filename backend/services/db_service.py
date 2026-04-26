"""
Supabase database service — executes validated SQL via RPC function.

SQL queries are validated by the sql_validator layer before reaching this module.
Execution is done via a PostgreSQL function (execute_readonly_sql) called through
Supabase's PostgREST RPC endpoint.
"""

import httpx
from config import get_settings
from logging_config import get_logger

logger = get_logger(__name__)


class DatabaseExecutionError(Exception):
    """Raised when the database execution returns an error that should be fallbacked."""
    pass


async def execute_sql(sql: str) -> list[dict]:
    """
    Execute a validated SQL query via Supabase's RPC endpoint.

    Calls the `execute_readonly_sql` PostgreSQL function which:
    - Verifies the query is a SELECT statement (server-side double-check)
    - Executes the query and returns results as JSON
    - IMPORTANT: Function MUST use SET LOCAL statement_timeout = '4000'
    - IMPORTANT: Function MUST be created with normal SECURITY INVOKER (NOT SECURITY DEFINER)
    - IMPORTANT: Function executes via `SELECT json_agg(t) FROM (query) t`

    Args:
        sql: A pre-validated SQL SELECT string.

    Returns:
        List of result rows as dictionaries.

    Raises:
        DatabaseExecutionError: If the query returns a bad request.
        RuntimeError: If the database is unreachable or auth fails.
    """
    settings = get_settings()
    rpc_url = f"{settings.SUPABASE_URL}/rest/v1/rpc/execute_readonly_sql"

    headers = {
        "apikey": settings.SUPABASE_KEY,
        "Authorization": f"Bearer {settings.SUPABASE_KEY}",
        "Content-Type": "application/json",
    }

    payload = {"query": sql}

    try:
        logger.info("Executing SQL via RPC payload: %s", payload)

        async with httpx.AsyncClient(timeout=settings.QUERY_TIMEOUT) as client:
            response = await client.post(rpc_url, headers=headers, json=payload)

        # ─── Handle response ─────────────────────────────────────────
        if response.status_code == 200:
            data = response.json()

            # RPC returns JSON — could be a list or null
            if data is None:
                logger.info("Query returned no rows.")
                return []

            if isinstance(data, list):
                logger.info("Query returned %d rows.", len(data))
                return data

            # Single object result (e.g., from aggregation)
            return [data] if data else []

        if response.status_code == 400:
            error_msg = response.text[:200] if response.text else "Unknown error"
            logger.error("RPC bad request: %s", error_msg)
            raise DatabaseExecutionError(
                "The query could not be processed. Please try rephrasing your question."
            )

        if response.status_code in (401, 403):
            logger.error("RPC auth error (details hidden).")
            raise RuntimeError(
                "Database access denied. Please contact the administrator."
            )

        if response.status_code == 404:
            logger.error("RPC function not found. Ensure execute_readonly_sql exists.")
            raise RuntimeError(
                "Database connection issue. Please try again."
            )
            
        logger.error("RPC error: status=%d", response.status_code)
        raise RuntimeError("Database connection issue. Please try again.")

    except httpx.TimeoutException:
        logger.error("Query timed out after %s seconds.", settings.QUERY_TIMEOUT)
        raise RuntimeError("The query took too long. Please try a simpler question.")

    except httpx.HTTPError:
        logger.error("HTTP transport error during query execution.")
        raise RuntimeError("Database connection failed. Please try again later.")

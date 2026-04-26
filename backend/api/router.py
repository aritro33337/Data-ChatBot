"""API endpoints — query and health check."""

import asyncio

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from api.schemas import QueryRequest, QueryResponse, ErrorResponse
from services.ai_service import classify_intent, generate_sql, humanize_response, generate_chat_title
from services.sql_validator import validate_sql, SQLValidationError
from services.db_service import execute_sql, DatabaseExecutionError
from middleware.rate_limiter import limiter
from config import get_settings
from logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1", tags=["query"])


@router.get(
    "/health",
    summary="Health check",
    response_model=dict,
)
@limiter.limit(lambda: get_settings().HEALTH_RATE_LIMIT)
async def health_check(request: Request):
    """Simple health check endpoint."""
    return {"status": "ok"}


@router.post(
    "/query",
    summary="Submit a natural language data query",
    response_model=QueryResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid input"},
        429: {"description": "Rate limit exceeded"},
        500: {"model": ErrorResponse, "description": "Internal error"},
    },
)
@limiter.limit(lambda: get_settings().QUERY_RATE_LIMIT)
async def submit_query(request: Request, body: QueryRequest):
    """
    End-to-end 3-Stage Hybrid AI Pipeline:
    1. Intent Classification (CHAT, DATA, HYBRID)
    2. SQL Route (if DATA/HYBRID -> generate, validate, execute)
    3. Conversational Route (generate smart reply blending intent + results)
    """
    api_key = request.headers.get("x-api-key")
    if api_key != "demo-secure-key":
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})

    settings = get_settings()
    user_query = body.query
    logger.info("Received query (length=%d).", len(user_query))

    # --- Stage 1: Intent Detection ---
    intent = await classify_intent(user_query)

    results = []
    
    # --- Stage 2: Data Retrieval (Only for DATA or HYBRID) ---
    if intent in ("DATA", "HYBRID"):
        try:
            raw_sql = await generate_sql(user_query)
            validated_sql = validate_sql(raw_sql)
            results = await asyncio.wait_for(
                execute_sql(validated_sql),
                timeout=settings.QUERY_TIMEOUT,
            )
            # Cap the response size
            results = results[:settings.MAX_RESPONSE_ROWS]
        except (SQLValidationError, DatabaseExecutionError) as e:
            logger.warning("Query translation or DB bad request failed: %s", str(e))
            intent = "DATA_ERROR_FALLBACK"
            results = [{"error_reason": str(e)}]
        except asyncio.TimeoutError:
            logger.error("Query execution timed out.")
            return QueryResponse(
                answer="That question took too long to look up! Maybe try something smaller?"
            )
        except RuntimeError as e:
            logger.error("Database or AI execution failed: %s", str(e), exc_info=True)
            return QueryResponse(
                answer=f"Data fetch failed. {str(e)}"
            )

    # --- Stage 3: Conversational Response ---
    # This fires for ALL intents (CHAT goes direct, DATA/HYBRID go with DB results)
    try:
        human_answer = await humanize_response(user_query, results, intent)
    except Exception:
        logger.error("Humanization failed everywhere, returning fallback.")
        return QueryResponse(
            answer="Hey, I'm having a small glitch talking to my brain right now. Please try again soon!"
        )

    return QueryResponse(answer=human_answer)

@router.post(
    "/title",
    summary="Generate a title for a new chat session",
    response_model=QueryResponse,
)
@limiter.limit(lambda: get_settings().QUERY_RATE_LIMIT)
async def submit_title(request: Request, body: QueryRequest):
    """Generate a title string from the first user message."""
    api_key = request.headers.get("x-api-key")
    if api_key != "demo-secure-key":
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})

    title = await generate_chat_title(body.query)
    return QueryResponse(answer=title)
